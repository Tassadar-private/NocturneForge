"""Kategorie, kontakty i lokalizacje w bazie. Pomijane, gdy baza nie jest skonfigurowana (brak DB_NAME)."""

from __future__ import annotations

from django.db import IntegrityError, transaction
from django.urls import reverse

from tests.pomocnicze import HX
from tests.wspolne.test_konta_baza import _ZKontami
from wspolne import mock, services
from wspolne.models import Kategoria, Kontakt, Lokalizacja


class _JakoWlasciciel(_ZKontami):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.wlasciciel, backend="django.contrib.auth.backends.ModelBackend")

    def wyslij(self, nazwa, dane=None, *args):
        return self.client.post(reverse(nazwa, args=args), dane or {}, **HX)

    def zapisane(self, r, cel):
        self.assertEqual(r.get("HX-Redirect"), reverse(cel), r.content.decode()[:3000])


class KategorieTest(_JakoWlasciciel):
    def test_startowe_takie_jak_przykladowe(self):
        for modul in Kategoria.MODULY:
            self.assertEqual([(k.nazwa, k.kolor) for k in services.get_categories(modul)],
                             [(k.nazwa, k.kolor) for k in mock.get_categories(modul)])

    def test_dodaj_zmien_usun(self):
        self.zapisane(self.wyslij("wspolne:kategorie_dodaj", {"modul": "kalendarz", "nazwa": "Sport", "kolor": "szary"}),
                      "wspolne:kategorie")
        k = Kategoria.objects.get(nazwa="Sport")
        self.assertContains(self.client.get(reverse("wspolne:kategorie")), "Sport")
        self.assertContains(self.client.get(reverse("wspolne:kategorie_edytuj", args=[k.id]), **HX), 'value="Sport"')
        self.zapisane(self.wyslij("wspolne:kategorie_edytuj", {"nazwa": "SPORT", "kolor": "zielony"}, k.id), "wspolne:kategorie")
        k.refresh_from_db()
        self.assertEqual((k.nazwa, k.kolor, k.modul), ("SPORT", "zielony", "kalendarz"))
        self.client.get(reverse("wspolne:kategorie_usun", args=[k.id]))  # samo otwarcie okna nic nie usuwa
        self.assertTrue(Kategoria.objects.filter(pk=k.id).exists())
        self.zapisane(self.wyslij("wspolne:kategorie_usun", None, k.id), "wspolne:kategorie")
        self.assertFalse(Kategoria.objects.filter(pk=k.id).exists())

    def test_powtorzona_nazwa_tylko_w_innym_module(self):
        dane = {"nazwa": "praca", "kolor": "szary"}
        self.assertContains(self.wyslij("wspolne:kategorie_dodaj", {"modul": "kalendarz", **dane}), "już jest w tym module")
        self.zapisane(self.wyslij("wspolne:kategorie_dodaj", {"modul": "finanse", **dane}), "wspolne:kategorie")


class KontaktyTest(_JakoWlasciciel):
    DANE = {"imie": "Jan", "nazwisko": "Testowy", "rola": "serwis", "telefon": "600 100 200", "email": ""}

    def test_dodaj_zmien_usun(self):
        self.assertContains(self.client.get(reverse("homebase:kontakty")), "Nie ma jeszcze żadnych kontaktów")
        self.zapisane(self.wyslij("homebase:kontakty_dodaj", self.DANE), "homebase:kontakty")
        k = Kontakt.objects.get()
        self.assertEqual((services.get_contacts("serwis"), services.get_contacts("najemca")), ([k], []))
        lista = self.client.get(reverse("homebase:kontakty"))
        self.assertContains(lista, "Jan T.")
        self.assertNotContains(lista, "600 100 200")  # pełny numer dopiero w oknie
        self.assertNotContains(self.client.get(reverse("homebase:kontakty"), {"rola": "najemca"}), "Jan T.")
        self.assertContains(self.client.get(reverse("homebase:kontakty_edytuj", args=[k.id]), **HX), "600 100 200")
        self.zapisane(self.wyslij("homebase:kontakty_edytuj", {**self.DANE, "rola": "najemca"}, k.id), "homebase:kontakty")
        self.assertEqual(services.get_contact(k.id).rola, "najemca")
        self.zapisane(self.wyslij("homebase:kontakty_usun", None, k.id), "homebase:kontakty")
        self.assertEqual(services.get_contacts(), [])

    def test_blad_nic_nie_zapisuje(self):
        self.assertContains(self.wyslij("homebase:kontakty_dodaj", {**self.DANE, "telefon": ""}), "Podaj telefon albo e-mail")
        self.assertEqual(Kontakt.objects.count(), 0)


class LokalizacjeTest(_JakoWlasciciel):
    def setUp(self):
        super().setUp()
        self.dom = Lokalizacja.objects.create(nazwa="Dom", poziom="dom")
        self.pokoj = Lokalizacja.objects.create(nazwa="Kuchnia", poziom="pokoj", rodzic=self.dom)
        self.szafa = Lokalizacja.objects.create(nazwa="Szafka", poziom="szafa", rodzic=self.pokoj, kod_qr="QR-1")

    def test_od_pustej_bazy(self):
        for m in (self.szafa, self.pokoj, self.dom):
            m.delete()
        self.assertContains(self.client.get(reverse("homebase:pokoje")), "Zacznij od domu")
        self.zapisane(self.wyslij("homebase:pokoje_dodaj", {"nazwa": "Mieszkanie", "poziom": "dom"}), "homebase:pokoje")
        self.assertContains(self.client.get(reverse("homebase:pokoje")), "Mieszkanie")

    def test_dodanie_w_srodku(self):
        r = self.client.get(reverse("homebase:pokoje_dodaj"), {"w": self.szafa.id}, **HX)
        self.assertContains(r, f'<option value="{self.szafa.id}" selected>Dom › Kuchnia › Szafka</option>', html=True)
        self.assertContains(r, '<option value="polka" selected>półka</option>', html=True)
        self.zapisane(self.wyslij("homebase:pokoje_dodaj", {"nazwa": "Górna", "poziom": "polka", "rodzic": self.szafa.id,
                                                            "kod_qr": "qr-2"}), "homebase:pokoje")
        self.assertEqual(Lokalizacja.objects.get(nazwa="Górna").kod_qr, "QR-2")
        self.assertIn("Dom › Kuchnia › Szafka › Górna", dict(services.sciezki_lokalizacji()).values())

    def test_bledne_miejsca(self):
        for dane, blad in (
            ({"nazwa": "X", "poziom": "pokoj"}, "Wybierz, w czym to jest"),
            ({"nazwa": "X", "poziom": "dom", "rodzic": self.dom.id}, "nie leży w niczym. Zostaw"),
            ({"nazwa": "X", "poziom": "pokoj", "rodzic": self.szafa.id}, "w czymś większym"),
            ({"nazwa": "kuchnia", "poziom": "pokoj", "rodzic": self.dom.id}, "Takie miejsce już tu jest"),
            ({"nazwa": "X", "poziom": "polka", "rodzic": self.szafa.id, "kod_qr": "qr-1"}, "Ten kod ma już"),
            ({"nazwa": "dom", "poziom": "dom"}, "Takie miejsce już tu jest"),
        ):
            with self.subTest(dane=dane):
                self.assertContains(self.wyslij("homebase:pokoje_dodaj", dane), blad)
        self.assertEqual(Lokalizacja.objects.count(), 3)

    def test_zmiana_nie_robi_petli(self):
        zmien = lambda m, **d: self.wyslij("homebase:pokoje_edytuj", {"nazwa": m.nazwa, **d}, m.id)  # noqa: E731
        self.assertContains(zmien(self.pokoj, poziom="polka", rodzic=self.szafa.id), "W środku są już miejsca")
        self.assertContains(zmien(self.pokoj, poziom="pokoj", rodzic=self.pokoj.id), "Formularz zawiera błędy")
        self.zapisane(zmien(self.pokoj, nazwa="Kuchnia 2", poziom="pokoj", rodzic=self.dom.id), "homebase:pokoje")
        self.zapisane(zmien(self.szafa, poziom="szafa", rodzic=self.dom.id, kod_qr="QR-1"), "homebase:pokoje")
        self.szafa.refresh_from_db()
        self.assertEqual(self.szafa.rodzic_id, self.dom.id)

    def test_usuwanie(self):
        self.assertContains(self.wyslij("homebase:pokoje_usun", None, self.pokoj.id), "Najpierw je usuń albo przenieś")
        self.assertEqual(Lokalizacja.objects.count(), 3)
        self.zapisane(self.wyslij("homebase:pokoje_usun", None, self.szafa.id), "homebase:pokoje")
        self.assertEqual(Lokalizacja.objects.count(), 2)

    def test_baza_pilnuje_domu(self):
        for dane in ({"poziom": "pokoj"}, {"poziom": "dom", "rodzic": self.dom}):
            with self.assertRaises(IntegrityError), transaction.atomic():
                Lokalizacja.objects.create(nazwa="X", **dane)


class DostepTest(_JakoWlasciciel):
    def test_gosc_nic_nie_zmieni(self):
        k = Kontakt.objects.create(imie="Jan", rola="serwis", telefon="600100200")
        self.client.force_login(self.gosc, backend="django.contrib.auth.backends.ModelBackend")
        for nazwa in ("homebase:kontakty_edytuj", "homebase:kontakty_usun"):
            self.assertEqual(self.client.post(reverse(nazwa, args=[k.id])).status_code, 403)
        self.assertEqual(self.client.get(reverse("wspolne:kategorie")).status_code, 403)
        self.assertTrue(Kontakt.objects.filter(pk=k.id).exists())
