from datetime import timedelta

from django.test import SimpleTestCase
from django.urls import reverse
from django.utils import timezone

from tests.pomocnicze import HX, StronyMixin


def _pn():
    d = timezone.localdate()
    return d - timedelta(days=d.weekday())


def _trening_id():
    return f"trening-{_pn():%Y%m%d}"


class KalendarzStronyTest(StronyMixin, SimpleTestCase):
    @property
    def strony(self):
        return [
            "kalendarz:index",
            ("kalendarz:index", [], f"?od={_pn() + timedelta(days=7):%Y-%m-%d}"),
            "kalendarz:miesiac",
            ("kalendarz:miesiac", [], "?m=2027-02"),
            "kalendarz:dodaj",
            "kalendarz:szybkie",
            ("kalendarz:dodaj", [], f"?dzien={_pn():%Y-%m-%d}"),
            ("kalendarz:krok", ["jednodniowe"]),
            ("kalendarz:krok", ["dluzsze"]),
            ("kalendarz:krok", ["jednodniowe"], "?sprawdz=1"),
            ("kalendarz:krok", ["dluzsze"], "?sprawdz=1&tytul=Wyjazd&data_od=2030-03-04&data_do=2030-03-06"),
            ("kalendarz:wolne", [], "?typ=jednodniowe"),
            ("kalendarz:wolne", [], "?typ=dluzsze&szukaj=1&data_od=2030-03-04&data_do=2030-03-06"),
            ("kalendarz:dodaj_rodzaj", ["kilkugodzinne"]),
            ("kalendarz:dodaj_rodzaj", ["okresowe"]),
            ("kalendarz:dodaj_rodzaj", ["kilkudniowe"]),
            ("kalendarz:dodaj_rodzaj", ["calodniowe"]),
            ("kalendarz:dodaj_rodzaj", ["kilkugodzinne"], "?start=2027-01-05T10:00&koniec=2027-01-05T11:00"),
            ("kalendarz:dodaj_rodzaj", ["kilkugodzinne"], f"?dzien={_pn():%Y-%m-%d}"),
            ("kalendarz:wybierz", [], "?akcja=edytuj"),
            ("kalendarz:wybierz", [], "?akcja=usun"),
            ("kalendarz:akcja", ["edytuj"], "?ids=e1"),
            ("kalendarz:akcja", ["edytuj"], "?ids=e1&ids=e2"),
            ("kalendarz:akcja", ["edytuj"], "?ids=e3"),
            ("kalendarz:akcja", ["edytuj"], "?ids=e4"),
            ("kalendarz:akcja", ["edytuj"], f"?ids={_trening_id()}&zakres=nastepne"),
            ("kalendarz:akcja", ["przesun"], "?ids=e1&ids=e2"),
            "kalendarz:szukaj",
            ("kalendarz:szukaj", [], "?tekst=trening"),
            "kalendarz:wolne",
            ("kalendarz:wolne", [], f"?od={_pn():%Y-%m-%d}&do={_pn() + timedelta(days=3):%Y-%m-%d}&czas_trwania=60&godz_od=08:00&godz_do=22:00"),
            "kalendarz:jak_dzialac",
        ]

    @property
    def fragmenty(self):
        return [
            ("kalendarz:index", [], f"?od={_pn() + timedelta(days=7):%Y-%m-%d}"),
            ("kalendarz:miesiac", [], "?m=2027-01"),
            ("kalendarz:dodaj", [], "?typ=jednodniowe"),
            ("kalendarz:wolne", [], "?typ=dluzsze"),
            ("kalendarz:wolne", [], "?typ="),
            ("kalendarz:wydarzenie", ["e1"]),
            ("kalendarz:wydarzenie", [_trening_id()]),
            ("kalendarz:wybierz", [], f"?akcja=przesun&od={_pn() - timedelta(days=7):%Y-%m-%d}"),
            ("kalendarz:akcja", ["usun"], "?ids=e1"),
            ("kalendarz:akcja", ["edytuj"], f"?ids={_trening_id()}"),  # okno zakresu
            ("kalendarz:akcja", ["usun"], ""),  # brak wyboru
            ("kalendarz:szukaj", [], "?tekst=dentysta&kategoria=3"),
            ("kalendarz:wolne", [], f"?od={_pn():%Y-%m-%d}&do={_pn() + timedelta(days=6):%Y-%m-%d}&czas_trwania=120&godz_od=08:00&godz_do=22:00"),
            ("kalendarz:regula_podglad", [], "?czestotliwosc=co_tydzien&interwal=1&dni_tygodnia=0&dni_tygodnia=3&data=2027-01-04&koniec_typ=liczba&liczba_wystapien=4"),
        ]

    @property
    def posty(self):
        sroda = _pn() + timedelta(days=2)
        wspolne = {"kategoria": "1", "kalendarz": "1", "status": "potwierdzone", "strefa": "Europe/Warsaw"}
        return [
            # bez konfliktu → zapis-atrapa
            (("kalendarz:dodaj_rodzaj", ["kilkugodzinne"]),
             {**wspolne, "tytul": "Test", "data": "2030-03-04", "godz_od": "10:00", "godz_do": "11:00"},
             "Zapis niezaimplementowany (backend)"),
            # błąd walidacji: koniec przed startem
            (("kalendarz:dodaj_rodzaj", ["kilkugodzinne"]),
             {**wspolne, "tytul": "Test", "data": "2030-03-04", "godz_od": "12:00", "godz_do": "11:00"},
             "Koniec musi być po starcie"),
            # konflikt ze „Spotkanie z Anną” → okno konfliktu
            (("kalendarz:dodaj_rodzaj", ["kilkugodzinne"]),
             {**wspolne, "tytul": "Kolizja", "data": f"{sroda:%Y-%m-%d}", "godz_od": "18:15", "godz_do": "18:45"},
             "Konflikt terminów"),
            # decyzja z okna konfliktu
            (("kalendarz:dodaj_rodzaj", ["kilkugodzinne"]),
             {**wspolne, "tytul": "Kolizja", "data": f"{sroda:%Y-%m-%d}", "godz_od": "18:15", "godz_do": "18:45",
              "decyzja_konfliktu": "wstepne"},
             "Zapis jako wstępne"),
            (("kalendarz:dodaj_rodzaj", ["kilkugodzinne"]),
             {**wspolne, "tytul": "Kolizja", "data": f"{sroda:%Y-%m-%d}", "godz_od": "18:15", "godz_do": "18:45",
              "decyzja_konfliktu": "przesun"},
             "Zaproponowano wolny termin"),
            # okresowe: tydzień bez dni → błąd
            (("kalendarz:dodaj_rodzaj", ["okresowe"]),
             {**wspolne, "tytul": "Basen", "data": "2030-03-04", "godz_od": "10:00", "godz_do": "11:00",
              "czestotliwosc": "co_tydzien", "interwal": "1", "koniec_typ": "nigdy"},
             "Wybierz co najmniej jeden dzień tygodnia"),
            (("kalendarz:dodaj_rodzaj", ["kilkudniowe"]),
             {**wspolne, "tytul": "Wyjazd", "start": "2030-03-04T10:00", "koniec": "2030-03-06T18:00"},
             "Zapis niezaimplementowany (backend)"),
            (("kalendarz:dodaj_rodzaj", ["calodniowe"]),
             {**wspolne, "tytul": "Urlop", "data_od": "2030-03-04", "data_do": "2030-03-01"},
             "Data końca nie może być przed datą początku"),
            (("kalendarz:szybkie", []), {"tekst": "Kino jutro 19:30 w Cinema City"}, "Rozpoznano"),
            (("kalendarz:szybkie", []), {}, "Wpisz tekst albo wybierz szablon"),
            # edycja jednego: czas bez zmian → bez sprawdzania konfliktów
            (("kalendarz:akcja", ["edytuj"], "?ids=e7"),
             {**wspolne, "edytowane_id": "e7", "tytul": "Serwis pralki (nowy)", "data": f"{sroda:%Y-%m-%d}",
              "godz_od": "18:30", "godz_do": "19:30"},
             "konfliktów pominięte"),
            (("kalendarz:akcja", ["edytuj"], "?ids=e1&ids=e2"), {"status": "wstepne"}, "Zapis niezaimplementowany"),
            (("kalendarz:akcja", ["edytuj"], "?ids=e1&ids=e2"), {}, "Nie wybrano żadnej zmiany"),
            (("kalendarz:akcja", ["przesun"], "?ids=e2"), {"tryb": "plus", "przesuniecie_h": "48"}, "Zapis niezaimplementowany"),
            (("kalendarz:akcja", ["usun"], "?ids=e1"), {"potwierdzenie": "on"}, "Zapis niezaimplementowany"),
            (("kalendarz:akcja", ["usun"], "?ids=e1"), {}, "Zaznacz potwierdzenie"),
        ]

    def test_konflikt_otwiera_dialog(self):
        sroda = _pn() + timedelta(days=2)
        r = self.client.post(
            reverse("kalendarz:dodaj_rodzaj", args=["kilkugodzinne"]),
            {"kategoria": "1", "kalendarz": "1", "status": "potwierdzone", "strefa": "Europe/Warsaw",
             "tytul": "Kolizja", "data": f"{sroda:%Y-%m-%d}", "godz_od": "18:15", "godz_do": "18:45"},
            **HX,
        )
        self.assertEqual(r["HX-Retarget"], "#nf-dialog-body")

    def test_nieznany_rodzaj_404(self):
        self.assertEqual(self.client.get(reverse("kalendarz:dodaj_rodzaj", args=["xyz"])).status_code, 404)
