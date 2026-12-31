"""Szukanie terminu (żądany → ten sam dzień → kolejne dni) i reguły powtarzania."""

from datetime import date, datetime, time, timedelta
from unittest import mock as um

from django.http import QueryDict
from django.test import SimpleTestCase
from django.urls import reverse
from django.utils import timezone

from kalendarz import forms as f
from kalendarz import mock
from tests.pomocnicze import HX, JakoWlascicielMixin

PN = date(2030, 3, 4)  # poniedziałek
Regula = mock.RegulaPowtarzania


def dt(d, h, m=0):
    return timezone.make_aware(datetime.combine(d, time(h, m)))


def wyd(id, start, koniec, **kw):
    return mock.Wydarzenie(id, id, "kilkugodzinne", start, koniec, 1, **kw)


class ZWydarzeniami(SimpleTestCase):
    def ustaw(self, *wydarzenia):
        p = um.patch.object(mock, "_wszystkie", return_value=sorted(wydarzenia, key=lambda e: e.start))
        p.start()
        self.addCleanup(p.stop)

    def sprawdz(self, t, start, koniec, sposob):
        self.assertIsNotNone(t)
        self.assertEqual((timezone.localtime(t.start), timezone.localtime(t.koniec), t.sposob), (start, koniec, sposob))


class PropozycjaTest(ZWydarzeniami):
    def test_wolny_termin_zostaje(self):
        self.ustaw(wyd("a", dt(PN, 9), dt(PN, 10)))
        self.sprawdz(mock.propose_slot(dt(PN, 10), dt(PN, 11)), dt(PN, 10), dt(PN, 11), "zadany")

    def test_45_min_po_ostatnim(self):
        self.ustaw(wyd("a", dt(PN, 9), dt(PN, 10)), wyd("b", dt(PN, 17), dt(PN, 18, 30)))
        self.sprawdz(mock.propose_slot(dt(PN, 9), dt(PN, 10)), dt(PN, 19, 15), dt(PN, 20, 15), "po_ostatnim")

    def test_dokladnie_do_konca_dnia(self):
        self.ustaw(wyd("a", dt(PN, 19), dt(PN, 20, 15)))
        self.sprawdz(mock.propose_slot(dt(PN, 19), dt(PN, 20)), dt(PN, 21), dt(PN, 22), "po_ostatnim")

    def test_luka_gdy_po_ostatnim_za_pozno(self):
        self.ustaw(wyd("a", dt(PN, 7), dt(PN, 9)), wyd("b", dt(PN, 14), dt(PN, 21, 30)))
        self.sprawdz(mock.propose_slot(dt(PN, 15), dt(PN, 16)), dt(PN, 12, 15), dt(PN, 13, 15), "inna_godzina")

    def test_nastepny_dzien_o_tej_samej_godzinie(self):
        self.ustaw(wyd("a", dt(PN, 7), dt(PN, 21, 30)))
        wt = PN + timedelta(1)
        self.sprawdz(mock.propose_slot(dt(PN, 15), dt(PN, 16)), dt(wt, 15), dt(wt, 16), "inny_dzien")

    def test_do_dnia_ogranicza(self):
        self.ustaw(wyd("a", dt(PN, 7), dt(PN, 21, 30)))
        self.assertIsNone(mock.propose_slot(dt(PN, 15), dt(PN, 16), do_dnia=PN))

    def test_wstepne_i_calodniowe_nie_blokuja(self):
        self.ustaw(wyd("a", dt(PN, 9), dt(PN, 10), status="wstepne"),
                   wyd("b", dt(PN, 0), dt(PN + timedelta(1), 0), caly_dzien=True))
        self.sprawdz(mock.propose_slot(dt(PN, 9), dt(PN, 10)), dt(PN, 9), dt(PN, 10), "zadany")

    def test_kilkudniowe_i_calodniowe(self):
        self.ustaw(wyd("a", dt(PN, 9), dt(PN, 10)))
        sr = PN + timedelta(2)
        self.sprawdz(mock.propose_slot(dt(PN, 9), dt(sr, 12)), dt(PN, 10, 45), dt(sr, 13, 45), "po_ostatnim")
        self.sprawdz(mock.propose_slot(dt(PN, 0), dt(PN + timedelta(1), 0)),
                     dt(PN + timedelta(1), 0), dt(sr, 0), "inny_dzien")

    def test_dzis_bez_minionych_godzin(self):
        self.ustaw()
        with um.patch.object(timezone, "now", return_value=dt(PN, 15, 2)):
            t = mock.propose_slot(dt(PN, 9), dt(PN, 10))
            self.assertEqual(timezone.localtime(t.start), dt(PN, 15, 5))
            sloty = mock.find_free_slots(PN - timedelta(3), PN)
            self.assertEqual([timezone.localtime(s.start) for s in sloty], [dt(PN, 15, 5)])


class SeriaTest(ZWydarzeniami):
    def test_konflikt_w_pozniejszym_wystapieniu(self):
        d = PN + timedelta(weeks=3)
        self.ustaw(wyd("a", dt(d, 9), dt(d, 10)))
        r = Regula("co_tydzien", 1, [0])
        self.assertEqual(mock.check_conflicts(dt(PN, 9), dt(PN, 10)), [])
        self.assertEqual(len(mock.check_conflicts(dt(PN, 9), dt(PN, 10), regula=r)), 1)
        self.sprawdz(mock.propose_slot(dt(PN, 9), dt(PN, 10), regula=r), dt(PN, 10, 45), dt(PN, 11, 45), "po_ostatnim")

    def test_zmiana_dnia_przesuwa_serie(self):
        d = PN + timedelta(weeks=2)
        self.ustaw(wyd("a", dt(d, 7), dt(d, 21, 30)))
        t = mock.propose_slot(dt(PN, 9), dt(PN, 10), regula=Regula("co_tydzien", 1, [0, 3]))
        self.sprawdz(t, dt(PN + timedelta(1), 9), dt(PN + timedelta(1), 10), "inny_dzien")
        self.assertEqual(t.regula.dni_tygodnia, [1, 4])
        dane = f.OkresoweForm.dane_z_propozycja(QueryDict("czestotliwosc=co_tydzien&dni_tygodnia=0&dni_tygodnia=3"), t)
        self.assertEqual((dane["data"], dane.getlist("dni_tygodnia")), ("2030-03-05", ["1", "4"]))

    def test_zmiana_czasu_nie_przesuwa_godziny(self):
        terminy = mock.terminy_serii(dt(PN, 9), dt(PN, 10), Regula("co_tydzien", 1, [0]))
        self.assertEqual({timezone.localtime(s).hour for s, _ in terminy}, {9})

    def test_pomija_wlasna_serie(self):
        r = Regula("co_tydzien", 1, [0])
        self.ustaw(*[wyd(f"s-{i}", dt(PN + timedelta(weeks=i), 9), dt(PN + timedelta(weeks=i), 10), seria_id="s", regula=r)
                     for i in range(3)])
        self.assertEqual(mock.check_conflicts(dt(PN, 9), dt(PN, 11), ["s"], r), [])

    def test_wolne_terminy_serii(self):
        d = PN + timedelta(weeks=1)
        self.ustaw(wyd("a", dt(d, 8), dt(d, 20)))
        sloty = mock.find_free_slots(PN, PN, 60, regula=Regula("co_tydzien"))
        self.assertEqual([timezone.localtime(s.start) for s in sloty], [dt(PN, 20)])


class RegulaTest(SimpleTestCase):
    def test_czestotliwosci(self):
        for r, od, oczekiwane in [
            (Regula("codziennie", 2), PN, [date(2030, 3, 4), date(2030, 3, 6), date(2030, 3, 8)]),
            (Regula("co_tydzien", 2, [0, 2]), PN, [date(2030, 3, 4), date(2030, 3, 6), date(2030, 3, 18)]),
            (Regula("co_miesiac"), date(2030, 1, 31), [date(2030, 1, 31), date(2030, 3, 31), date(2030, 5, 31)]),
            (Regula("co_miesiac", 3), PN, [date(2030, 3, 4), date(2030, 6, 4), date(2030, 9, 4)]),
            (Regula("co_rok"), date(2028, 2, 29), [date(2028, 2, 29), date(2032, 2, 29), date(2036, 2, 29)]),
        ]:
            with self.subTest(r=r):
                self.assertEqual(r.wystapienia(od, 3), oczekiwane)

    def test_koniec(self):
        self.assertEqual(len(Regula("co_rok", koniec_typ="liczba", liczba_wystapien=2).wystapienia(PN, 9)), 2)
        self.assertEqual(len(Regula("codziennie", koniec_typ="data", koniec_data=PN + timedelta(3)).wystapienia(PN, 9)), 4)
        self.assertEqual(len(Regula("co_rok", 99).wystapienia(date(9950, 1, 1), 9)), 1)
        self.assertEqual(len(Regula("codziennie").wystapienia(date(9999, 12, 30), 9)), 2)

    def test_opis(self):
        self.assertEqual([Regula("co_miesiac", n).opis() for n in (1, 3, 6)], ["Co miesiąc", "Co 3 miesiące", "Co 6 miesięcy"])


class WidokiTerminowTest(JakoWlascicielMixin, ZWydarzeniami):
    WSPOLNE = {"kategoria": "1", "kalendarz": "1", "status": "potwierdzone", "strefa": "Europe/Warsaw", "tytul": "Basen",
               "data": f"{PN}", "godz_od": "09:00", "godz_do": "10:00", "interwal": "1", "koniec_typ": "nigdy"}

    def dodaj(self, **dane):
        return self.client.post(reverse("kalendarz:dodaj_rodzaj", args=["okresowe"]), {**self.WSPOLNE, **dane}, **HX)

    def test_kazda_czestotliwosc_przechodzi(self):
        self.ustaw()
        for czest, _ in f.CZESTOTLIWOSCI:
            with self.subTest(czest=czest):
                self.assertContains(self.dodaj(czestotliwosc=czest, dni_tygodnia=["0"]), "Zapis niezaimplementowany")

    def test_konflikt_serii_i_przesuniecie(self):
        d = PN + timedelta(weeks=1)
        self.ustaw(wyd("a", dt(d, 7), dt(d, 21, 30)))
        dane = {"czestotliwosc": "co_tydzien", "dni_tygodnia": ["0"]}
        r = self.dodaj(**dane)
        self.assertEqual(r["HX-Retarget"], "#nf-dialog-body")
        r = self.dodaj(**dane, decyzja_konfliktu="przesun")
        self.assertContains(r, "Najbliższy wolny dzień")
        self.assertEqual(r.context["form"]["dni_tygodnia"].value(), ["1"])
        self.assertTrue(r.context["form"].is_valid())

    def test_brak_propozycji(self):
        self.ustaw(*[wyd(f"x{i}", dt(PN + timedelta(i), 0), dt(PN + timedelta(i + 1), 0)) for i in range(40)])
        r = self.dodaj(czestotliwosc="co_tydzien", dni_tygodnia=["0"], decyzja_konfliktu="przesun")
        self.assertContains(r, "Nie udało się znaleźć")

    def test_wolne_terminy_z_godzina(self):
        self.ustaw(wyd("a", dt(PN, 9), dt(PN, 10)))
        q = {"typ": "jednodniowe", "od": f"{PN}", "do": f"{PN}", "czas_trwania": "60", "godzina": "09:00"}
        r = self.client.get(reverse("kalendarz:wolne"), {**q, "powtarzaj": "co_kwartal"}, **HX)
        self.assertContains(r, "45 min po ostatnim wydarzeniu")
        self.assertContains(r, "/dodaj/krok/jednodniowe/?data=2030-03-04&amp;godzina=10:45&amp;czas_trwania=60&amp;powtarzaj=co_kwartal")
        for godzina in ("07:00", "21:30"):  # poza domyślnym 8:00–22:00, ale podane wprost
            r = self.client.get(reverse("kalendarz:wolne"), {**q, "godzina": godzina}, **HX)
            self.assertContains(r, "Wybrana godzina jest wolna")
        r = self.client.get(reverse("kalendarz:wolne"), {**q, "godzina": "23:30"}, **HX)
        self.assertContains(r, "nie zmieści się tego dnia")

    def test_formularz_z_adresu(self):
        r = self.client.get(reverse("kalendarz:dodaj_rodzaj", args=["okresowe"]),
                            {"start": "2030-03-06T10:00", "koniec": "2030-03-06T11:00", "czestotliwosc": "co_2_tygodnie"})
        form = r.context["form"]
        self.assertEqual((form["dni_tygodnia"].value(), form["czestotliwosc"].value()), (["2"], "co_2_tygodnie"))

    def test_edycja_calej_serii_bez_konfliktu_z_soba(self):
        r7 = Regula("co_tydzien", 1, [0])
        self.ustaw(*[mock.Wydarzenie(f"s-{i}", "S", "okresowe", dt(PN + timedelta(weeks=i), 9), dt(PN + timedelta(weeks=i), 10),
                                     1, seria_id="s", regula=r7) for i in range(3)])
        r = self.client.post(reverse("kalendarz:akcja", args=["edytuj"]) + "?ids=s-0&zakres=wszystkie",
                             {**self.WSPOLNE, "godz_do": "11:00", "czestotliwosc": "co_tydzien", "dni_tygodnia": ["0"]}, **HX)
        self.assertContains(r, "Zapis niezaimplementowany")


class KrokPoKrokuTest(JakoWlascicielMixin, ZWydarzeniami):
    def krok(self, typ, **q):
        return self.client.get(reverse("kalendarz:krok", args=[typ]), {"sprawdz": "1", "tytul": "Basen", **q})

    def jednodniowe(self, **q):
        return self.krok("jednodniowe", **{"data": f"{PN}", "godzina": "09:00", "czas_trwania": "60", "powtarzaj": "", **q})

    def zapisz(self, opcja):
        return self.client.post(opcja["url"], dict(opcja["pola"]), **HX)

    def test_lista_rozwijana_steruje_polami(self):
        for nazwa in ("kalendarz:dodaj", "kalendarz:wolne"):
            for typ, sa, brak in (("", [], ["czas_trwania", "data_do"]), ("jednodniowe", ["czas_trwania"], ["data_do"]),
                                  ("dluzsze", ["data_od", "data_do"], ["czas_trwania"])):
                for hx in ({}, HX):
                    with self.subTest(nazwa=nazwa, typ=typ, hx=bool(hx)):
                        r = self.client.get(reverse(nazwa), {"typ": typ}, **hx)
                        for pole in sa:
                            self.assertContains(r, f'name="{pole}"')
                        for pole in brak:
                            self.assertNotContains(r, f'name="{pole}"')
                        if not hx:
                            self.assertContains(r, ">Kilkudniowe</option>")
                            self.assertEqual(r.context["typ"], typ)

    def test_zmiana_rodzaju_zachowuje_nazwe_i_dzien(self):
        r = self.client.get(reverse("kalendarz:dodaj"), {"typ": "dluzsze", "tytul": "Narty", "data": f"{PN}"}, **HX)
        self.assertEqual((r.context["form"]["tytul"].value(), r.context["form"]["data_od"].value()), ("Narty", f"{PN}"))

    def test_pytania_zalezne_od_typu(self):
        j = self.client.get(reverse("kalendarz:krok", args=["jednodniowe"]), {"dzien": f"{PN}"})
        self.assertContains(j, 'name="godzina"')
        self.assertNotContains(j, 'name="data_do"')
        self.assertEqual(j.context["form"]["data"].value(), f"{PN}")
        d = self.client.get(reverse("kalendarz:krok", args=["dluzsze"]))
        self.assertContains(d, 'name="data_do"')
        self.assertNotContains(d, 'name="godzina"')
        self.assertEqual(self.client.get(reverse("kalendarz:krok", args=["xyz"])).status_code, 404)

    def test_wolny_termin_zapis(self):
        self.ustaw()
        for powtarzaj, _ in f.POWTARZAJ:
            with self.subTest(powtarzaj=powtarzaj):
                r = self.jednodniowe(powtarzaj=powtarzaj)
                self.assertContains(r, "Ten termin jest wolny")
                self.assertContains(self.zapisz(r.context["moj"]), "Zapis niezaimplementowany")

    def test_zajety_termin_propozycja_i_mimo_to(self):
        self.ustaw(wyd("Trening", dt(PN, 9), dt(PN, 10)))
        r = self.jednodniowe()
        self.assertContains(r, "Ten termin jest zajęty")
        self.assertContains(r, "45 minut po ostatnim wydarzeniu")
        z = self.zapisz(r.context["propozycja"])
        self.assertContains(z, "10:45")
        self.assertContains(self.zapisz(r.context["moj"]), "Zapis mimo konfliktu")

    def test_seria_zmienia_dzien(self):
        self.ustaw(wyd("a", dt(PN, 7), dt(PN, 21, 30)))
        r = self.jednodniowe(powtarzaj="co_tydzien")
        self.assertIn(("dni_tygodnia", "1"), r.context["propozycja"]["pola"])
        self.assertContains(self.zapisz(r.context["propozycja"]), "Zapis niezaimplementowany")

    def test_dni_robocze_od_soboty(self):
        self.ustaw()
        r = self.jednodniowe(data=f"{PN - timedelta(2)}", powtarzaj="dni_robocze")
        self.assertEqual(timezone.localtime(r.context["moj"]["termin"].start), dt(PN, 9))

    def test_dluzsze(self):
        self.ustaw(wyd("a", dt(PN, 9), dt(PN, 10)))
        r = self.krok("dluzsze", data_od=f"{PN}", data_do=f"{PN + timedelta(2)}")
        self.assertContains(r, "W tych dniach masz już plany")
        p = r.context["propozycja"]
        self.assertEqual(dict(p["pola"])["data_od"], "2030-03-05")
        self.assertEqual(dict(p["pola"])["data_do"], "2030-03-07")
        self.assertContains(self.zapisz(p), "Zapis niezaimplementowany")
        self.assertContains(self.zapisz(r.context["moj"]), "Zapis mimo konfliktu")

    def wolne_dluzsze(self, od, do):
        return self.client.get(reverse("kalendarz:wolne"), {"typ": "dluzsze", "szukaj": "1", "data_od": od, "data_do": do}, **HX)

    def test_wolne_dluzsze(self):
        self.ustaw(*[wyd(f"x{i}", dt(PN + timedelta(i), 9), dt(PN + timedelta(i), 10)) for i in range(0, 90, 2)])
        r = self.wolne_dluzsze("2030-03-04", "2030-03-06")
        self.assertContains(r, "W tych dniach masz już plany")
        self.assertEqual([len(o["kolizje"]) for o in r.context["okresy"]], [2] + [1] * 5)
        self.assertContains(r, "/dodaj/krok/dluzsze/?data_od=2030-03-05&amp;data_do=2030-03-07")
        self.ustaw()
        self.assertContains(self.wolne_dluzsze("2030-03-04", "2030-03-06"), "Te dni są wolne")
        self.assertContains(self.wolne_dluzsze("2030-03-04", ""), "To pole jest wymagane")

    def test_zrozumiale_bledy(self):
        self.assertContains(self.jednodniowe(data="2020-01-01"), "Ten dzień już minął")
        self.assertContains(self.jednodniowe(godzina="23:30"), "nie zmieści się tego dnia")
        self.assertContains(self.krok("dluzsze", data_od=f"{PN}", data_do=f"{PN}"), "To jeden dzień")
        self.assertContains(self.krok("dluzsze", data_od="9999-12-30", data_do="9999-12-31"), "Najpóźniej")
