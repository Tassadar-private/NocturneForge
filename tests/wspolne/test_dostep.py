"""Poziomy dostępu: macierz dla WSZYSTKICH nazwanych URL-i z resolvera (bez ręcznej listy),
przyznania modułów, wygasanie, tryb podglądu, szuflada agentów i testy wycieku danych."""

from __future__ import annotations

import re
from datetime import timedelta
from unittest import mock as umock

from django.http import HttpResponse
from django.test import SimpleTestCase, override_settings
from django.urls import NoReverseMatch, URLPattern, URLResolver, get_resolver, include, path, reverse
from django.utils import timezone

from tests.pomocnicze import BEZ_BAZY, HX, JakoWlascicielMixin, ustaw_role
from wspolne import dostep
from wspolne import mock as wmock
from wspolne.nav import MODULY

LOGOWANIE = "/logowanie/"


# ---------------------------------------------------------------- pomocnicze

def _wartosc(nazwa: str, konwerter) -> str:
    """Przykładowa wartość argumentu adresu (int → 1, reszta → tekst pasujący do wzorca)."""
    typ = type(konwerter).__name__ if konwerter is not None else ""
    if typ == "IntConverter" or nazwa in ("id", "object_id", "pk"):
        return "1"
    if nazwa == "app_label":
        return "auth"
    return "x"


def wszystkie_adresy() -> list[tuple[str, str]]:
    """(view_name, url) dla każdego nazwanego wzorca z resolvera, z przykładowymi argumentami."""
    wynik = []

    def idz(wzorce, ns):
        for w in wzorce:
            if isinstance(w, URLResolver):
                idz(w.url_patterns, ":".join(x for x in (ns, w.namespace) if x) if w.namespace else ns)
            elif isinstance(w, URLPattern) and w.name:
                nazwa = f"{ns}:{w.name}" if ns else w.name
                konw = getattr(w.pattern, "converters", {}) or {}
                grupy = list(getattr(w.pattern.regex, "groupindex", {}).keys())
                kwargs = {g: _wartosc(g, konw.get(g)) for g in grupy}
                try:
                    url = reverse(nazwa, kwargs=kwargs) if kwargs else reverse(nazwa)
                except NoReverseMatch:
                    url = None
                wynik.append((nazwa, url, bool(kwargs)))

    idz(get_resolver().url_patterns, "")
    return wynik


def zablokowane(r) -> bool:
    """Middleware zatrzymał żądanie: 403 albo przekierowanie na logowanie (także HX-Redirect)."""
    if r.status_code == 403:
        return True
    if r.status_code in (301, 302) and r["Location"].startswith(LOGOWANIE):
        return True
    return r.has_header("HX-Redirect")


def _osoby(*osoby):
    return umock.patch.object(wmock, "get_osoby_z_dostepem", return_value=list(osoby))


DZIS = timezone.localdate()


class _Baza(SimpleTestCase):
    def setUp(self):
        super().setUp()
        self.enterContext(override_settings(NF_PODGLAD_ROLI=True, **BEZ_BAZY))


# ---------------------------------------------------------------- macierz

class MacierzDostepuTest(_Baza):
    """Każdy nazwany URL w trzech rolach. Lista adresów pochodzi z resolvera."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.adresy = wszystkie_adresy()

    def test_kazdy_adres_ma_przyklad(self):
        bez = [n for n, u, _ in self.adresy if u is None]
        self.assertEqual(bez, [], "Nie umiem zbudować adresu dla tych widoków — dopisz wartość w _wartosc().")
        self.assertGreater(len(self.adresy), 200)

    def _oczekiwane_dla_goscia(self, nazwa: str) -> bool:
        app, _, url_name = nazwa.partition(":")
        return nazwa in dostep.DLA_WSZYSTKICH or (
            app in dostep.GOSC_ZAWSZE and url_name in dostep.WIDOKI_GOSCIA.get(app, ())
        )

    def test_anonim(self):
        ustaw_role(self.client, "anonim")
        for nazwa, url, _ in self.adresy:
            if url is None:
                continue
            with self.subTest(widok=nazwa, url=url):
                r = self.client.get(url)
                if nazwa in dostep.DLA_WSZYSTKICH or nazwa.startswith(dostep.PREFIKS_TOKENU):
                    self.assertFalse(r.status_code == 302 and r["Location"].startswith(LOGOWANIE))
                else:
                    self.assertEqual(r.status_code, 302)
                    self.assertTrue(r["Location"].startswith(LOGOWANIE + "?next="), r["Location"])

    def test_anonim_htmx_dostaje_hx_redirect(self):
        ustaw_role(self.client, "anonim")
        for nazwa, url, _ in self.adresy:
            if url is None or nazwa in dostep.DLA_WSZYSTKICH or nazwa.startswith(dostep.PREFIKS_TOKENU):
                continue
            with self.subTest(widok=nazwa):
                r = self.client.get(url, **HX)
                self.assertEqual(r.status_code, 200)
                self.assertTrue(r["HX-Redirect"].startswith(LOGOWANIE + "?next="))

    def test_gosc_bez_przyznan(self):
        ustaw_role(self.client, "gosc", 1)  # Anna: tylko baza
        for nazwa, url, z_argumentami in self.adresy:
            if url is None or nazwa.startswith(dostep.PREFIKS_TOKENU):
                continue
            with self.subTest(widok=nazwa, url=url):
                r = self.client.get(url)
                if self._oczekiwane_dla_goscia(nazwa):
                    self.assertFalse(zablokowane(r), f"{nazwa}: {r.status_code}")
                    if not z_argumentami:
                        if r.status_code == 405:
                            self.assertIn("POST", r["Allow"], nazwa)  # widok tylko dla POST
                        else:
                            self.assertEqual(r.status_code, 200, nazwa)
                else:
                    self.assertEqual(r.status_code, 403)
                    self.assertContains(r, "Brak dostępu", status_code=403)

    def test_gosc_403_tylko_w_motywie_bez_szczegolow(self):
        ustaw_role(self.client, "gosc", 1)
        r = self.client.get(reverse("finanse:index"))
        self.assertEqual(r.status_code, 403)
        self.assertContains(r, "<html", status_code=403)
        self.assertNotContains(r, "Budżet", status_code=403)
        self.assertNotContains(r, "Finanse", status_code=403)

    def test_wlasciciel(self):
        ustaw_role(self.client, "wlasciciel")
        for nazwa, url, z_argumentami in self.adresy:
            if url is None or nazwa.startswith(dostep.PREFIKS_TOKENU):
                continue
            with self.subTest(widok=nazwa, url=url):
                r = self.client.get(url)
                self.assertFalse(zablokowane(r), f"{nazwa}: {r.status_code}")
                if z_argumentami or nazwa.startswith("admin:"):
                    continue  # przykładowe id może nie istnieć (404 z widoku); admin wymaga bazy
                if r.status_code == 405:
                    self.assertIn("POST", r["Allow"], nazwa)  # widok tylko dla POST
                else:
                    self.assertEqual(r.status_code, 200, nazwa)


# ---------------------------------------------------------------- przyznania

class PrzyznaniaTest(_Baza):
    def _gosc(self, osoba):
        ustaw_role(self.client, "gosc", osoba.id)

    def test_moduly_do_przyznania(self):
        for app in sorted(dostep.DO_PRZYZNANIA):
            url = reverse(f"{app}:index")
            bez = wmock.Osoba(10, "Bez", "znajomi")
            z = wmock.Osoba(11, "Z", "znajomi", frozenset({app}), DZIS + timedelta(days=5))
            bezterminowo = wmock.Osoba(12, "Stały", "rodzina", frozenset({app}))
            wygasly = wmock.Osoba(13, "Stary", "znajomi", frozenset({app}), DZIS - timedelta(days=1))
            with self.subTest(app=app), _osoby(bez, z, bezterminowo, wygasly):
                self._gosc(bez)
                self.assertEqual(self.client.get(url).status_code, 403)
                self._gosc(z)
                self.assertEqual(self.client.get(url).status_code, 200)
                self._gosc(bezterminowo)
                self.assertEqual(self.client.get(url).status_code, 200)
                self._gosc(wygasly)
                self.assertEqual(self.client.get(url).status_code, 403)

    def test_dostep_wazny_do_dzis_wlacznie(self):
        o = wmock.Osoba(20, "Dziś", "znajomi", frozenset({"wiedza"}), DZIS)
        with _osoby(o):
            self._gosc(o)
            self.assertEqual(self.client.get(reverse("wiedza:index")).status_code, 200)

    def test_przyznanie_modulu_spoza_listy_nic_nie_daje(self):
        o = wmock.Osoba(30, "Ola", "rodzina", frozenset({"magazyn", "finanse"}))
        with _osoby(o):
            self._gosc(o)
            self.assertEqual(self.client.get(reverse("magazyn:index")).status_code, 403)
            self.assertEqual(self.client.get(reverse("finanse:index")).status_code, 403)
            start = self.client.get(reverse("wspolne:index"))
            self.assertNotContains(start, reverse("magazyn:index"))
            self.assertNotContains(start, '<span class="heks__nazwa">Magazyn</span>')

    def test_przyznany_modul_tylko_widoki_goscia(self):
        o = wmock.Osoba(40, "Czytelnik", "znajomi", frozenset({"biblioteka"}))
        with _osoby(o):
            self._gosc(o)
            self.assertEqual(self.client.get(reverse("biblioteka:polecanie")).status_code, 200)
            self.assertEqual(self.client.get(reverse("biblioteka:statystyki")).status_code, 403)
            self.assertEqual(self.client.get(reverse("biblioteka:pozycja", args=[1])).status_code, 403)

    def test_formularz_dostepow_odrzuca_modul_bez_widoku_goscia(self):
        ustaw_role(self.client, "wlasciciel")
        r = self.client.post(reverse("wspolne:dostepy_zapisz", args=[1]), {"moduly": ["magazyn"]}, **HX)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Formularz zawiera błędy")
        strona = self.client.get(reverse("wspolne:dostepy"))
        for app in ("magazyn", "finanse", "trening"):
            self.assertNotContains(strona, f'value="{app}"')
        for app in dostep.DO_PRZYZNANIA:
            self.assertContains(strona, f'value="{app}"')


class DostepyEkranTest(_Baza):
    def test_tylko_wlasciciel(self):
        url = reverse("wspolne:dostepy")
        ustaw_role(self.client, "anonim")
        self.assertTrue(self.client.get(url)["Location"].startswith(LOGOWANIE))
        ustaw_role(self.client, "gosc", 3)
        self.assertEqual(self.client.get(url).status_code, 403)
        ustaw_role(self.client, "wlasciciel")
        r = self.client.get(url)
        self.assertEqual(r.status_code, 200)
        for o in wmock.get_osoby_z_dostepem():
            self.assertContains(r, o.nazwa)
        self.assertContains(r, "dostęp wygasł")
        self.assertContains(r, "Podgląd jako")

    def test_dialogi_i_posty(self):
        ustaw_role(self.client, "wlasciciel")
        r = self.client.get(reverse("wspolne:dostepy_dodaj"), **HX)
        self.assertNotContains(r, "<html")
        r = self.client.post(reverse("wspolne:dostepy_dodaj"),
                             {"nazwa": "Ola", "grupa": "rodzina", "moduly": ["wiedza"]}, **HX)
        self.assertContains(r, "Zapis niezaimplementowany (backend)")
        r = self.client.post(reverse("wspolne:dostepy_zapisz", args=[2]), {"moduly": ["biblioteka"]}, **HX)
        self.assertContains(r, "Zapis niezaimplementowany (backend)")
        r = self.client.get(reverse("wspolne:dostepy_usun", args=[2]), **HX)
        self.assertContains(r, "Usuń osobę")
        r = self.client.post(reverse("wspolne:dostepy_usun", args=[2]), {}, **HX)
        self.assertContains(r, "Zapis niezaimplementowany (backend)")


# ---------------------------------------------------------------- rejestr i tryb podglądu

def _nowy_widok(request):
    return HttpResponse("nowy widok")


from config import urls as _glowne  # noqa: E402

urlpatterns = _glowne.urlpatterns + [
    path("test-nowy/", include(([path("", _nowy_widok, name="nowy")], "nowa_aplikacja"))),
]


@override_settings(ROOT_URLCONF=__name__)
class RejestrTest(_Baza):
    def test_widok_bez_wpisu_tylko_dla_wlasciciela(self):
        url = reverse("nowa_aplikacja:nowy")
        ustaw_role(self.client, "anonim")
        self.assertEqual(self.client.get(url).status_code, 302)
        ustaw_role(self.client, "gosc", 3)
        self.assertEqual(self.client.get(url).status_code, 403)
        ustaw_role(self.client, "wlasciciel")
        self.assertContains(self.client.get(url), "nowy widok")

    def test_rejestr_spojny(self):
        self.assertLessEqual(dostep.DO_PRZYZNANIA, set(dostep.WIDOKI_GOSCIA))
        self.assertLessEqual(dostep.GOSC_ZAWSZE, set(dostep.WIDOKI_GOSCIA))
        aplikacje = {m.app for m in MODULY}
        self.assertLessEqual(set(dostep.WIDOKI_GOSCIA), aplikacje)


@override_settings(**BEZ_BAZY)
class TrybPodgladuTest(SimpleTestCase):
    @override_settings(NF_PODGLAD_ROLI=False)
    def test_bez_trybu_podgladu_ciasteczko_nic_nie_daje(self):
        ustaw_role(self.client, "wlasciciel")
        r = self.client.get(reverse("kalendarz:index"))
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r["Location"].startswith(LOGOWANIE))
        start = self.client.get(reverse("wspolne:index"))
        self.assertNotContains(start, "przyp-lista")
        self.assertNotContains(start, "Podgląd roli")

    @override_settings(NF_PODGLAD_ROLI=False)
    def test_przelacznik_bez_trybu_to_404(self):
        r = self.client.post(reverse("wspolne:podglad_roli"), {"widok": "wlasciciel"})
        self.assertEqual(r.status_code, 404)

    @override_settings(NF_PODGLAD_ROLI=True)
    def test_przelacznik_ustawia_ciasteczka(self):
        r = self.client.post(reverse("wspolne:podglad_roli"), {"widok": "gosc:2", "next": "/kalendarz/"})
        self.assertRedirects(r, "/kalendarz/", fetch_redirect_response=False)
        self.assertEqual(r.cookies["nf_rola"].value, "gosc")
        self.assertEqual(r.cookies["nf_osoba"].value, "2")
        r = self.client.post(reverse("wspolne:podglad_roli"), {"widok": "wlasciciel", "next": "https://zly.example/"})
        self.assertEqual(r["Location"], "/")

    @override_settings(NF_PODGLAD_ROLI=True)
    def test_przelacznik_odrzuca_nieznana_role(self):
        r = self.client.post(reverse("wspolne:podglad_roli"), {"widok": "admin"})
        self.assertEqual(r.status_code, 400)


# ---------------------------------------------------------------- start, szuflady, etykiety

class StartWedlugRoliTest(_Baza):
    def test_anonim_widzi_dwa_panele_dla_gosci(self):
        ustaw_role(self.client, "anonim")
        r = self.client.get(reverse("wspolne:index"))
        self.assertContains(r, 'class="heks"', count=2)
        self.assertContains(r, f'href="{reverse("kalendarz:sprawdz")}"')
        self.assertContains(r, f'href="{reverse("wspolne:logowanie")}?next={reverse("prezenty:index")}"')
        self.assertNotContains(r, "przyp-lista")
        for m in MODULY:
            if m.app not in ("kalendarz", "prezenty"):
                self.assertNotContains(r, m.nazwa)

    def test_gosc_widzi_tylko_swoje_heksy_bez_przypomnien(self):
        for osoba_id, oczekiwane in ((1, {"prezenty", "kalendarz"}), (3, {"prezenty", "kalendarz", "jedzenie", "wiedza"}),
                                     (4, {"prezenty", "kalendarz"})):
            ustaw_role(self.client, "gosc", osoba_id)
            r = self.client.get(reverse("wspolne:index"))
            with self.subTest(osoba=osoba_id):
                self.assertContains(r, 'class="heks"', count=len(oczekiwane))
                self.assertContains(r, "plaster--maly")
                self.assertNotContains(r, "przyp-lista")
                for m in MODULY:
                    if m.app in oczekiwane:
                        self.assertContains(r, reverse(f"{m.app}:index"))
                    else:
                        self.assertNotContains(r, f'href="{reverse(m.app + ":index")}"')

    def test_wlasciciel_widzi_pelny_plaster(self):
        ustaw_role(self.client, "wlasciciel")
        r = self.client.get(reverse("wspolne:index"))
        self.assertContains(r, 'class="heks"', count=len(MODULY))
        self.assertContains(r, "przyp-lista")
        self.assertNotContains(r, '<span class="heks__nazwa">Stan agentów</span>')


class SzufladaAgentowTest(_Baza):
    def test_u_wlasciciela_na_kazdej_stronie_poza_agentami(self):
        ustaw_role(self.client, "wlasciciel")
        for m in MODULY:
            with self.subTest(modul=m.app):
                self.assertContains(self.client.get(reverse(f"{m.app}:index")), 'id="szuflada-agentow"')
        self.assertContains(self.client.get(reverse("wspolne:index")), 'id="szuflada-agentow"')
        agenci = self.client.get(reverse("wspolne:agenci"))
        self.assertNotContains(agenci, 'id="szuflada-agentow"')
        self.assertNotContains(agenci, 'class="uchwyt-agentow"')

    def test_nie_ma_jej_u_goscia_ani_anonima(self):
        ustaw_role(self.client, "gosc", 3)
        self.assertNotContains(self.client.get(reverse("kalendarz:index")), "szuflada-agentow")
        ustaw_role(self.client, "anonim")
        self.assertNotContains(self.client.get(reverse("wspolne:index")), "szuflada-agentow")
        self.assertNotContains(self.client.get(reverse("wspolne:logowanie")), "szuflada-agentow")

    def test_fragment_listy_bez_html(self):
        ustaw_role(self.client, "wlasciciel")
        r = self.client.get(reverse("wspolne:agenci_lista"), **HX)
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, "<html")
        self.assertContains(r, 'id="agenci-lista"')
        self.assertContains(self.client.get(reverse("wspolne:index")), 'hx-trigger="nf-otworz once"')


class EtykietaWidocznosciTest(_Baza):
    def test_etykiety_u_wlasciciela(self):
        ustaw_role(self.client, "wlasciciel")
        self.assertContains(self.client.get(reverse("kalendarz:index")), "Widoczne dla wszystkich gości")
        bib = self.client.get(reverse("biblioteka:index")).content.decode()
        etykieta = re.search(r'<p class="widocznosc">(.*?)</p>', bib, re.S).group(1)
        self.assertIn("Widoczne dla: Tomek", etykieta)
        self.assertNotIn("Piotr", etykieta)  # wygasły dostęp nie liczy się do „widoczne dla”
        self.assertNotContains(self.client.get(reverse("magazyn:index")), 'class="widocznosc"')
        self.assertNotContains(self.client.get(reverse("biblioteka:statystyki")), 'class="widocznosc"')

    def test_gosc_nie_widzi_etykiety_ani_linku_dostepy(self):
        ustaw_role(self.client, "gosc", 2)
        r = self.client.get(reverse("biblioteka:index"))
        self.assertNotContains(r, 'class="widocznosc"')
        self.assertNotContains(r, reverse("wspolne:dostepy"))


# ---------------------------------------------------------------- wycieki w widokach gościa

class WyciekKalendarzTest(_Baza):
    def setUp(self):
        super().setUp()
        ustaw_role(self.client, "gosc", 1)

    def test_tydzien_i_miesiac_bez_pol_prywatnych(self):
        from kalendarz.mock import ZajetyBlok

        for nazwa in ("kalendarz:index", "kalendarz:miesiac"):
            r = self.client.get(reverse(nazwa))
            with self.subTest(widok=nazwa):
                self.assertEqual(r.status_code, 200)
                for prywatne in ("Bilety w skrzynce", "Filharmonia", "Kawiarnia", "Dentysta", "Spotkanie z Anną",
                                 "Siłownia", "bilet_pkp", "Prywatny", "Rozmowa techniczna", "kalendarz:wydarzenie",
                                 "/kalendarz/wydarzenie/"):
                    self.assertNotContains(r, prywatne)
                for klucz in ("kategorie", "kalendarze", "wydarzenia"):
                    self.assertNotIn(klucz, r.context)
                bloki = [b for d in r.context.get("dni", []) for b in d["bloki"]] + \
                        [b for t in r.context.get("tygodnie", []) for d in t for b in d["bloki"]]
                self.assertTrue(bloki)
                self.assertTrue(all(type(b) is ZajetyBlok for b in bloki))
        tydzien = self.client.get(reverse("kalendarz:index"))
        self.assertContains(tydzien, "Urodziny mamy")  # udostępnione: tytuł i czas
        self.assertContains(tydzien, "Zajęty")

    def test_fragment_htmx_gosc(self):
        r = self.client.get(reverse("kalendarz:index") + "?od=2026-01-05", **HX)
        self.assertNotContains(r, "<html")
        self.assertNotContains(r, "+ Dodaj")


class WyciekBibliotekaTest(_Baza):
    def setUp(self):
        super().setUp()
        ustaw_role(self.client, "gosc", 2)  # Tomek: Biblioteka

    def test_co_juz_mam(self):
        from biblioteka.mock import TytulGoscia

        r = self.client.get(reverse("biblioteka:index"))
        self.assertEqual(r.status_code, 200)
        self.assertTrue(all(type(t) is TytulGoscia for t in r.context["tytuly"]))
        for prywatne in ("ocena", "Ocena", "Piotr N.", "Anna K.", "postęp", "Statystyki", "/10"):
            self.assertNotContains(r, prywatne)
        self.assertNotContains(r, "Wiedźmin: Ostatnie życzenie")  # status „chcę” — jeszcze nie mam

    def test_polecanie(self):
        from biblioteka.mock import TytulGoscia

        r = self.client.get(reverse("biblioteka:polecanie") + "?kategoria=&gatunek=")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(all(type(t) is TytulGoscia for t in r.context["wyniki"]))
        self.assertNotContains(r, "dla_kogo")
        self.assertNotContains(r, "Ocena")


class WyciekJedzenieTest(_Baza):
    def setUp(self):
        super().setUp()
        ustaw_role(self.client, "gosc", 3)  # Marta: Jedzenie + Wiedza

    def test_tylko_udostepnione_bez_makro(self):
        lista = self.client.get(reverse("jedzenie:przepisy"))
        self.assertContains(lista, "Kurczak z ryżem")
        self.assertNotContains(lista, "Owsianka")
        self.assertEqual(self.client.get(reverse("jedzenie:index")).status_code, 200)
        karta = self.client.get(reverse("jedzenie:przepis", args=[1]))
        self.assertContains(karta, "Pierś z kurczaka")
        for prywatne in ("kcal", "Białko", "Zmień makro", "Plan", "Spiżarnia", "Zakupy", "sha256"):
            self.assertNotContains(karta, prywatne)
        self.assertEqual(self.client.get(reverse("jedzenie:przepis", args=[2])).status_code, 404)
        self.assertEqual(self.client.get(reverse("jedzenie:plan")).status_code, 403)


class WyciekWiedzaTest(_Baza):
    def setUp(self):
        super().setUp()
        ustaw_role(self.client, "gosc", 3)

    def test_portfolio_bez_materialow_i_wyniku(self):
        r = self.client.get(reverse("wiedza:index"))
        self.assertContains(r, "LPIC-1")
        for prywatne in ("CCNA", "AZ-104", "Security+", "samoocena", "Samoocena", "78%", "Ścieżki"):
            self.assertNotContains(r, prywatne)
        karta = self.client.get(reverse("wiedza:certyfikat", args=["lpic1"]))
        self.assertContains(karta, "LPIC-1")
        for prywatne in ("78%", "Wynik", "Materiały", "Sesje", "odnowienie"):
            self.assertNotContains(karta, prywatne)
        self.assertEqual(self.client.get(reverse("wiedza:certyfikat", args=["ccna"])).status_code, 404)
        self.assertEqual(self.client.get(reverse("wiedza:samoocena", args=["lpic1"])).status_code, 403)


class PrywatnoscTest(JakoWlascicielMixin, SimpleTestCase):
    def test_noindex_i_robots(self):
        self.assertContains(self.client.get(reverse("wspolne:index")), '<meta name="robots" content="noindex, nofollow">')
        ustaw_role(self.client, "anonim")
        r = self.client.get("/robots.txt")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.content.decode(), "User-agent: *\nDisallow: /\n")
        self.assertContains(self.client.get(reverse("wspolne:logowanie")), "noindex, nofollow")

    def test_favicon(self):
        self.assertContains(self.client.get(reverse("wspolne:index")), 'rel="icon" href="/static/img/favicon.svg"')


class KalendarzPublicznyTest(_Baza):
    """Niezalogowany: tylko zajęty / wolny (bez tytułów, nawet udostępnionych) i zaproszenie."""

    def setUp(self):
        super().setUp()
        ustaw_role(self.client, "anonim")

    def test_sprawdz_bez_tytulow(self):
        from kalendarz.mock import ZajetyBlok

        r = self.client.get(reverse("kalendarz:sprawdz"))
        self.assertEqual(r.status_code, 200)
        for prywatne in ("Urodziny mamy", "Dentysta", "Trening", "Filharmonia", "/kalendarz/wydarzenie/", 'href="/kalendarz/"'):
            self.assertNotContains(r, prywatne)
        self.assertContains(r, "Zajęty")
        bloki = [b for d in r.context["dni"] for b in d["bloki"]]
        self.assertTrue(bloki)
        self.assertTrue(all(type(b) is ZajetyBlok and b.tytul == "" for b in bloki))
        r = self.client.get(reverse("kalendarz:sprawdz") + "?od=2026-01-05", **HX)
        self.assertNotContains(r, "<html")
        self.assertContains(r, 'id="kal-siatka"')

    def test_reszta_kalendarza_wymaga_logowania(self):
        for nazwa in ("kalendarz:index", "kalendarz:miesiac", "kalendarz:dodaj"):
            self.assertTrue(self.client.get(reverse(nazwa))["Location"].startswith(LOGOWANIE), nazwa)
        self.assertTrue(self.client.get(reverse("prezenty:index"))["Location"].startswith(LOGOWANIE))

    def test_zaproszenie(self):
        url = reverse("kalendarz:zaproszenie")
        r = self.client.get(url + "?dzien=2030-01-02", **HX)
        self.assertNotContains(r, "<html")
        self.assertContains(r, 'value="2030-01-02"')
        jutro = (DZIS + timedelta(days=1)).isoformat()
        dane = {"kto": "Ola", "kontakt": "ola@example.com", "tytul": "Grill", "data": jutro, "godz_od": "18:00", "godz_do": "21:00"}
        r = self.client.post(url, dane, **HX)
        self.assertContains(r, "Zapis niezaimplementowany (backend)")
        self.assertRegex(r.content.decode(), "Ten termin jest u mnie wolny|jestem zajęty")
        wczoraj = (DZIS - timedelta(days=1)).isoformat()
        r = self.client.post(url, {**dane, "data": wczoraj, "godz_do": "17:00"}, **HX)
        self.assertContains(r, "Ta data już minęła.")
        self.assertContains(r, "Koniec musi być po początku.")

    def test_kolizja_z_zajetym_terminem(self):
        from kalendarz import mock as km

        b = next(b for b in km.get_public_busy(DZIS + timedelta(days=1), DZIS + timedelta(days=14)) if not b.caly_dzien)
        lokalnie = timezone.localtime(b.start)
        dane = {"kto": "Ola", "kontakt": "ola@example.com", "tytul": "Kawa", "data": lokalnie.date().isoformat(),
                "godz_od": lokalnie.strftime("%H:%M"), "godz_do": (lokalnie + timedelta(minutes=30)).strftime("%H:%M")}
        r = self.client.post(reverse("kalendarz:zaproszenie"), dane, **HX)
        self.assertContains(r, "W tym czasie jestem zajęty")


class NawigacjaOkresuTest(_Baza):
    """Strzałki okresu prowadzą do tego samego widoku (zmienna `widok` z base.html nie może jej przesłaniać)."""

    def test_strzalki_tygodnia_i_miesiaca(self):
        przypadki = [
            ("wlasciciel", None, "kalendarz:index", "?od="),
            ("wlasciciel", None, "kalendarz:miesiac", "?m="),
            ("gosc", 1, "kalendarz:index", "?od="),
            ("gosc", 1, "kalendarz:miesiac", "?m="),
            ("anonim", None, "kalendarz:sprawdz", "?od="),
        ]
        for rola, osoba, nazwa, parametr in przypadki:
            ustaw_role(self.client, rola, osoba)
            with self.subTest(rola=rola, widok=nazwa):
                html = self.client.get(reverse(nazwa)).content.decode()
                linki = re.findall(r'href="([^"]*)"[^>]*aria-label="(?:Poprzedni|Następny)', html)
                self.assertEqual(len(linki), 2, linki)
                for link in linki:
                    self.assertTrue(link.startswith(reverse(nazwa) + parametr), link)
                    self.assertRegex(link, r"=\d{4}-\d{2}")


class DlaRekruteraTest(_Baza):
    """Szuflada i strona techniczna: dla każdego, bez danych użytkownika."""

    def test_strona_dla_kazdej_roli(self):
        for rola, osoba in (("anonim", None), ("gosc", 1), ("wlasciciel", None)):
            ustaw_role(self.client, rola, osoba)
            with self.subTest(rola=rola):
                r = self.client.get(reverse("wspolne:o_projekcie"))
                self.assertEqual(r.status_code, 200)
                self.assertContains(r, "<h1>O projekcie</h1>", html=False)
                self.assertNotContains(r, 'id="szuflada-rekrutera"')  # na tej stronie bez szuflady
                tresc = r.content.decode().split('<main id="tresc"', 1)[1].split("</main>", 1)[0]
                for prywatne in ("przyp-lista", "Urodziny mamy", "Dentysta", "Anna", "Marta", "@"):
                    self.assertNotIn(prywatne, tresc)
                liczby = r.context["liczby"]
                self.assertEqual(liczby["moduly"], len(MODULY))
                self.assertGreater(liczby["adresy"], 200)
                self.assertGreater(liczby["testy"], 100)

    def test_szuflada_na_kazdej_stronie(self):
        ustaw_role(self.client, "anonim")
        for url in (reverse("wspolne:index"), reverse("kalendarz:sprawdz"), reverse("wspolne:logowanie")):
            with self.subTest(url=url):
                r = self.client.get(url)
                self.assertContains(r, 'id="szuflada-rekrutera"')
                self.assertContains(r, f'href="{reverse("wspolne:o_projekcie")}"')
                self.assertContains(r, 'aria-controls="szuflada-rekrutera"')
