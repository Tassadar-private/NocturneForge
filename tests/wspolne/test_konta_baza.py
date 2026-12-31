"""Prawdziwe konta w bazie: logowanie, limit prób, role z grup, ekran Dostępy i macierz dostępu.
Pomijane, gdy baza nie jest skonfigurowana (brak DB_NAME)."""

from __future__ import annotations

from datetime import timedelta
from io import StringIO
from unittest import skipUnless

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.sessions.models import Session
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from tests.pomocnicze import HX, ustaw_role
from tests.wspolne.test_dostep import LOGOWANIE, wszystkie_adresy, zablokowane
from wspolne import dostep, osoby
from wspolne.models import Osoba, Przydzial

HASLO = "Testowe-Haslo-42"
User = get_user_model()


@skipUnless(settings.NF_BAZA, "Test wymaga bazy (DB_NAME).")
@override_settings(NF_PODGLAD_ROLI=False, PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class _ZKontami(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.wlasciciel = User.objects.create_superuser("Szef", password=HASLO)
        cls.gosc = osoby.dodaj("Ola", "rodzina")
        cls.gosc.set_password(HASLO)
        cls.gosc.save()

    def _zaloguj(self, login, haslo=HASLO, **dane):
        return self.client.post(reverse("wspolne:logowanie"), {"login": login, "haslo": haslo, **dane}, **HX)


class LogowanieTest(_ZKontami):
    def test_wlasciciel_widzi_wszystko(self):
        r = self._zaloguj("Szef")
        self.assertEqual(r["HX-Redirect"], "/")
        for nazwa in ("finanse:index", "wspolne:dostepy", "wspolne:plan_budowy", "admin:index"):
            self.assertEqual(self.client.get(reverse(nazwa)).status_code, 200, nazwa)
        self.assertContains(self.client.get("/"), "Zalogowano jako <strong>Szef</strong>")

    def test_gosc_widzi_swoje(self):
        self._zaloguj("OLA")  # wielkość liter w loginie nie ma znaczenia
        self.assertEqual(self.client.get(reverse("prezenty:index")).status_code, 200)
        self.assertEqual(self.client.get(reverse("biblioteka:index")).status_code, 403)
        self.assertEqual(self.client.get(reverse("wspolne:dostepy")).status_code, 403)
        self.assertEqual(self.client.get("/admin/").status_code, 403)

    def test_konto_bez_grupy_nic_nie_widzi(self):
        User.objects.create_user("obcy", password=HASLO)
        self._zaloguj("obcy")
        self.assertEqual(self.client.get(reverse("kalendarz:index")).status_code, 302)

    def test_nowa_osoba_bez_hasla_sie_nie_zaloguje(self):
        osoby.dodaj("Nowy", "znajomi")
        for haslo in ("", "!", "nowy"):
            self.assertNotIn("HX-Redirect", self._zaloguj("nowy", haslo))

    def test_sesja_w_bazie_i_wylogowanie(self):
        self._zaloguj("Szef", zapamietaj="on")
        self.assertEqual(self.client.session.get_expiry_age(), 60 * 60 * 24 * 30)
        self.assertEqual(Session.objects.count(), 1)
        self.client.post(reverse("wspolne:wylogowanie"))
        self.assertEqual(Session.objects.count(), 0)
        self.assertEqual(self.client.get(reverse("finanse:index")).status_code, 302)

    def test_limit_prob(self):
        for _ in range(settings.AXES_FAILURE_LIMIT - 1):
            self.assertContains(self._zaloguj("szef", "zle"), "Nieprawidłowy login lub hasło.")
        self.assertContains(self._zaloguj("Szef", "zle"), osoby.KOMUNIKAT_BLOKADY)
        r = self._zaloguj("Szef")  # dobre hasło też czeka
        self.assertContains(r, osoby.KOMUNIKAT_BLOKADY)
        self.assertNotContains(r, HASLO)
        self.assertEqual(self.client.get(reverse("finanse:index")).status_code, 302)
        # inne konto i inny adres nie są zablokowane
        self.assertEqual(self._zaloguj("ola")["HX-Redirect"], "/")
        r = self.client.post(reverse("wspolne:logowanie"), {"login": "Szef", "haslo": HASLO}, REMOTE_ADDR="10.0.0.9", **HX)
        self.assertEqual(r["HX-Redirect"], "/")


class DostepyWBazieTest(_ZKontami):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.wlasciciel, backend="django.contrib.auth.backends.ModelBackend")

    def test_dodanie_osoby(self):
        r = self.client.post(reverse("wspolne:dostepy_dodaj"),
                             {"nazwa": "Paweł K.", "grupa": "znajomi", "moduly": ["wiedza"]}, **HX)
        self.assertEqual(r["HX-Redirect"], reverse("wspolne:dostepy"))
        o = next(o for o in osoby.wszystkie() if o.nazwa == "Paweł K.")
        self.assertEqual((o.login, o.grupa, o.moduly_dodatkowe, o.ma_haslo), ("pawel-k", "znajomi", {"wiedza"}, False))
        strona = self.client.get(reverse("wspolne:dostepy"))
        self.assertContains(strona, "Paweł K.")
        self.assertContains(strona, "brak hasła")
        self.assertContains(strona, "znajomi i inni")

    def test_zajety_login(self):
        r = self.client.post(reverse("wspolne:dostepy_dodaj"), {"nazwa": "OLA", "grupa": "znajomi"}, **HX)
        self.assertContains(r, "jest już zajęty")
        self.assertEqual(Osoba.objects.count(), 1)

    def test_zapis_przydzialow_i_wygasanie(self):
        url = reverse("wspolne:dostepy_zapisz", args=[self.gosc.pk])
        dzis = timezone.localdate()
        gosc = self.client_class()
        gosc.force_login(self.gosc, backend="django.contrib.auth.backends.ModelBackend")
        for wazne_do, status in ((dzis, 200), ("", 200), (dzis - timedelta(days=1), 403)):
            with self.subTest(wazne_do=wazne_do):
                self.client.post(url, {"moduly": ["biblioteka"], "wazne_do": wazne_do}, **HX)
                self.assertEqual(gosc.get(reverse("biblioteka:index")).status_code, status)
        self.client.post(url, {"moduly": ["magazyn"]}, **HX)  # spoza listy: odrzucone, bez zmian
        self.assertEqual([p.modul for p in Przydzial.objects.all()], ["biblioteka"])

    def test_haslo_i_wylogowanie_po_zmianie(self):
        gosc = self.client_class()
        gosc.force_login(self.gosc, backend="django.contrib.auth.backends.ModelBackend")
        self.assertEqual(gosc.get(reverse("kalendarz:index")).status_code, 200)
        url = reverse("wspolne:dostepy_haslo", args=[self.gosc.pk])
        self.assertContains(self.client.get(url, **HX), "Ustaw hasło")
        self.assertContains(self.client.post(url, {"haslo": "12345678", "powtorz": "12345678"}, **HX), "Formularz zawiera błędy")
        self.assertContains(self.client.post(url, {"haslo": "Inne-Haslo-9", "powtorz": "x"}, **HX), "nie są takie same")
        r = self.client.post(url, {"haslo": "Inne-Haslo-9", "powtorz": "Inne-Haslo-9"}, **HX)
        self.assertEqual(r["HX-Redirect"], reverse("wspolne:dostepy"))
        self.assertEqual(gosc.get(reverse("kalendarz:index")).status_code, 302)

    def test_usuniecie_wylogowuje(self):
        gosc = self.client_class()
        gosc.force_login(self.gosc, backend="django.contrib.auth.backends.ModelBackend")
        self.client.post(reverse("wspolne:dostepy_usun", args=[self.gosc.pk]), {}, **HX)
        self.assertEqual(gosc.get(reverse("kalendarz:index")).status_code, 302)
        self.assertFalse(User.objects.filter(pk=self.gosc.pk).exists())

    def test_wlasciciela_nie_da_sie_usunac_ani_zmienic(self):
        for nazwa in ("dostepy_usun", "dostepy_haslo", "dostepy_zapisz"):
            r = self.client.post(reverse(f"wspolne:{nazwa}", args=[self.wlasciciel.pk]), {}, **HX)
            self.assertEqual(r.status_code, 404, nazwa)

    def test_polecenie_dodaj_osobe(self):
        self.assertEqual(set(Group.objects.values_list("name", flat=True)), {"rodzina", "znajomi"})
        out = StringIO()
        for _ in range(2):  # drugi raz pomija istniejące
            call_command("dodaj_osobe", "Ala", "Jan", grupa="znajomi", stdout=out)
        self.assertEqual(len(osoby.wszystkie()), 3)


class PodgladZKontamiTest(_ZKontami):
    """Ciasteczko podglądu działa tylko u zalogowanego właściciela i tylko w trybie DEBUG."""

    @override_settings(NF_PODGLAD_ROLI=True)
    def test_tylko_wlasciciel(self):
        ustaw_role(self.client, "wlasciciel")
        self.assertEqual(self.client.get(reverse("finanse:index")).status_code, 302)
        self.assertEqual(self.client.post(reverse("wspolne:podglad_roli"), {"widok": "wlasciciel"}).status_code, 404)
        self.client.force_login(self.gosc, backend="django.contrib.auth.backends.ModelBackend")
        self.assertEqual(self.client.get(reverse("finanse:index")).status_code, 403)
        self.client.force_login(self.wlasciciel, backend="django.contrib.auth.backends.ModelBackend")
        ustaw_role(self.client, "gosc", self.gosc.pk)
        self.assertEqual(self.client.get(reverse("finanse:index")).status_code, 403)
        self.assertContains(self.client.get("/"), "Podgląd roli")

    def test_bez_debug_nic_nie_daje(self):
        self.client.force_login(self.wlasciciel, backend="django.contrib.auth.backends.ModelBackend")
        ustaw_role(self.client, "anonim")
        self.assertEqual(self.client.get(reverse("finanse:index")).status_code, 200)


class MacierzNaKontachTest(_ZKontami):
    """Każdy nazwany URL dla anonima, gościa i właściciela — na prawdziwych kontach."""

    def _sprawdz(self, oczekiwane):
        for nazwa, url, _ in wszystkie_adresy():
            if url is None or nazwa.startswith(dostep.PREFIKS_TOKENU):
                continue
            with self.subTest(widok=nazwa):
                r = self.client.get(url)
                self.assertLess(r.status_code, 500)
                if nazwa.startswith("admin:") and oczekiwane(nazwa):
                    # panel admina sam odpowiada 403 / 302 (np. dziennik prób jest tylko do odczytu)
                    self.assertFalse(r.has_header("Location") and r["Location"].startswith(LOGOWANIE))
                    continue
                self.assertEqual(not zablokowane(r), oczekiwane(nazwa), f"{nazwa}: {r.status_code}")

    def test_anonim(self):
        self._sprawdz(lambda n: n in dostep.DLA_WSZYSTKICH)
        self.assertTrue(self.client.get(reverse("finanse:index"))["Location"].startswith(LOGOWANIE))

    def test_gosc(self):
        self.client.force_login(self.gosc, backend="django.contrib.auth.backends.ModelBackend")

        def wolno(nazwa):
            app, _, url_name = nazwa.partition(":")
            return nazwa in dostep.DLA_WSZYSTKICH or (
                app in dostep.GOSC_ZAWSZE and url_name in dostep.WIDOKI_GOSCIA[app])

        self._sprawdz(wolno)

    def test_wlasciciel(self):
        self.client.force_login(self.wlasciciel, backend="django.contrib.auth.backends.ModelBackend")
        self._sprawdz(lambda n: True)
