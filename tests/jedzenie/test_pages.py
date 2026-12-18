from django.test import SimpleTestCase
from django.urls import reverse

from tests.pomocnicze import JakoWlascicielMixin, HX, StronyMixin

MAKRO_OK = "kcal=600&bialko=60&tluszcz=12&wegle=68&tryb=wybrane&wybrane=1"


def _przepis(**extra):
    dane = {
        "nazwa": "Jajecznica", "porcje": "1", "kroki": "Rozbij jajka.\nSmaż.", "zrodlo_makro": "skladniki",
        "skl-TOTAL_FORMS": "2", "skl-INITIAL_FORMS": "0", "skl-MIN_NUM_FORMS": "1", "skl-MAX_NUM_FORMS": "40",
        "skl-0-produkt": "4", "skl-0-gramy": "10", "skl-1-produkt": "", "skl-1-gramy": "",
    }
    dane.update(extra)
    return dane


class JedzenieStronyTest(StronyMixin, SimpleTestCase):
    strony = [
        "jedzenie:index",
        "jedzenie:przepisy",
        ("jedzenie:przepisy", [], "?q=obiad"),
        "jedzenie:przepis_dodaj",
        ("jedzenie:przepis_dodaj", [], "?wiersze=6"),
        ("jedzenie:przepis", [1]),
        ("jedzenie:przepis", [4]),  # makro ręczne
        ("jedzenie:makro", [1]),
        ("jedzenie:makro", [4]),
        ("jedzenie:makro_podglad", [1], "?" + MAKRO_OK),
        "jedzenie:produkty",
        "jedzenie:plan",
        ("jedzenie:plan", [], "?tydzien=2027-01-06"),
        ("jedzenie:plan", [], "?tydzien=zle"),
        "jedzenie:spizarnia",
        "jedzenie:zakupy",
    ]
    fragmenty = [
        ("jedzenie:przepisy", [], "?q=owsianka"),
        ("jedzenie:makro_podglad", [1], "?" + MAKRO_OK),
        ("jedzenie:makro_podglad", [1], "?kcal=500&bialko=30&tluszcz=10&wegle=60&tryb=calosc"),
        ("jedzenie:makro_podglad", [4], "?kcal=400&bialko=20&tluszcz=0&wegle=0&tryb=wybrane&wybrane=1"),
        ("jedzenie:makro_podglad", [1], "?kcal=abc"),
        ("jedzenie:produkty", [], "?q=ry"),
        ("jedzenie:plan", [], "?tydzien=2027-01-11"),
        "jedzenie:plan_dodaj",
        ("jedzenie:spizarnia", [], "?miejsce=lodówka"),
        "jedzenie:zakupy_dodaj",
        ("jedzenie:zakupy_odhacz", [3]),
    ]
    posty = [
        ("jedzenie:przepis_dodaj", _przepis(), "Zapis niezaimplementowany (backend)"),
        ("jedzenie:przepis_dodaj", _przepis(**{"skl-0-gramy": ""}), "Podaj gramaturę"),
        ("jedzenie:przepis_dodaj", _przepis(**{"skl-0-produkt": "", "skl-0-gramy": ""}), "co najmniej jeden składnik"),
        ("jedzenie:przepis_dodaj", _przepis(zrodlo_makro="reczne", kcal="300"), "podaj wszystkie wartości"),
        (("jedzenie:makro", [1]), {"kcal": "600", "bialko": "60", "tluszcz": "12", "wegle": "68", "tryb": "wybrane",
                                   "wybrane": ["1"], "nazwa_wersji": "Więcej białka"}, "Oryginał przepisu zostaje bez zmian"),
        (("jedzenie:makro", [1]), {"kcal": "600", "bialko": "60", "tluszcz": "12", "wegle": "68", "tryb": "wybrane",
                                   "nazwa_wersji": "X"}, "Zaznacz co najmniej jeden składnik"),
        (("jedzenie:makro", [1]), {"kcal": "600", "bialko": "60", "tluszcz": "12", "wegle": "68", "tryb": "calosc"}, "Nazwij wersję"),
        ("jedzenie:plan_dodaj", {"dzien": "2027-01-05", "pora": "obiad", "przepis": "1", "porcje": "2"}, "Zapis niezaimplementowany"),
        ("jedzenie:plan_dodaj", {"dzien": "2027-01-05", "pora": "obiad", "porcje": "1"}, "Wybierz przepis albo wpisz nazwę"),
        ("jedzenie:zakupy_dodaj", {"nazwa": "Jajka", "ilosc": "10 szt."}, "Zapis niezaimplementowany"),
        ("jedzenie:zakupy_dodaj", {"nazwa": "", "ilosc": "1"}, "To pole jest wymagane"),
        (("jedzenie:zakupy_odhacz", [3]), {"pozycja_id": "3", "kupione": "on"}, "Zapis niezaimplementowany"),
    ]


class MakroTest(JakoWlascicielMixin, SimpleTestCase):
    def test_suwaki_sparowane_z_polami(self):
        html = self.client.get(reverse("jedzenie:makro", args=[1])).content.decode()
        self.assertIn('data-nf-para="id_kcal"', html)
        self.assertIn('data-nf-para="suwak-kcal"', html)
        self.assertIn('for="suwak-bialko"', html)
        self.assertIn('hx-trigger="input delay:300ms from:#form-makro"', html)

    def test_podglad_najblizszy_wynik(self):
        r = self.client.get(reverse("jedzenie:makro_podglad", args=[1]) + "?kcal=500&bialko=30&tluszcz=10&wegle=60&tryb=calosc", **HX)
        self.assertContains(r, "Najbliższy wynik")

    def test_podglad_dokladnie(self):
        # bieżące makro na porcję → trafione dokładnie
        r = self.client.get(reverse("jedzenie:makro_podglad", args=[1]) + "?kcal=544.8&bialko=44&tluszcz=10.8&wegle=68.4&tryb=calosc", **HX)
        self.assertNotContains(r, "Najbliższy wynik")
        self.assertContains(r, "etykieta--ok")
