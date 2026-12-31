from django.test import SimpleTestCase
from django.urls import reverse

from tests.pomocnicze import StronyMixin


class HomebaseStronyTest(StronyMixin, SimpleTestCase):
    strony = [
        "homebase:index",
        "homebase:lokalizacja",
        "homebase:miejsca",
        "homebase:obowiazki",
        "homebase:siec",
        "homebase:smart",
        ("homebase:smart", [], "?status=uwaga"),
        "homebase:kontakty",
        ("homebase:kontakty", [], "?rola=serwis"),
        "homebase:pokoje",
    ]
    fragmenty = [
        ("homebase:smart", [], "?status=blad"),
        "homebase:pokoje",
        "homebase:miejsca_dodaj",
        "homebase:obowiazki_dodaj",
        ("homebase:obowiazki_wykonane", [1]),
        "homebase:kontakty_dodaj",
        "homebase:pokoje_dodaj",
        ("homebase:pokoje_dodaj", [], "?w=7"),
    ]
    posty = [
        ("homebase:lokalizacja", {"adres": "ul. Nowa 2", "strefa_czasowa": "Europe/Warsaw",
                                  "domyslne_miejsce_wydarzen": "Dom"}, "Zapis niezaimplementowany (backend)"),
        ("homebase:lokalizacja", {"adres": "", "strefa_czasowa": "Europe/Warsaw",
                                  "domyslne_miejsce_wydarzen": "Dom"}, "To pole jest wymagane"),
        ("homebase:miejsca_dodaj", {"nazwa": "Działka", "typ": "inne", "adres": "Wieś 1"}, "Zapis niezaimplementowany"),
        ("homebase:miejsca_dodaj", {"nazwa": "Wyjazd", "typ": "wyjazd", "adres": "Gdańsk"}, "Dla wyjazdu podaj datę początku"),
        ("homebase:obowiazki_dodaj", {"nazwa": "Okna", "rodzaj": "sprzątanie", "co_ile_dni": "90"}, "Zapis niezaimplementowany"),
        ("homebase:obowiazki_dodaj", {"nazwa": "Okna", "rodzaj": "sprzątanie", "co_ile_dni": "0"}, "większa lub równa 1"),
        (("homebase:obowiazki_wykonane", [1]), {"obowiazek_id": "1", "data": "2026-12-18"}, "Zapis niezaimplementowany"),
        ("homebase:kontakty_dodaj", {"imie": "Hydraulik", "rola": "serwis"}, "Podaj telefon albo e-mail"),
        ("homebase:kontakty_dodaj", {"imie": "Hydraulik", "rola": "serwis", "telefon": "600 100 200"}, "Zapis niezaimplementowany"),
        ("homebase:pokoje_dodaj", {"nazwa": "Komoda", "poziom": "szafa", "rodzic": "7"}, "Zapis niezaimplementowany"),
        ("wspolne:kategorie_dodaj", {"modul": "kalendarz", "nazwa": "Sport", "kolor": "zielony"}, "Zapis niezaimplementowany"),
    ]

    def test_bez_bazy_nie_ma_zmian_i_usuwania(self):
        for nazwa in ("homebase:kontakty", "homebase:pokoje", "wspolne:kategorie"):
            for akcja in ("edytuj", "usun"):
                self.assertEqual(self.client.get(reverse(f"{nazwa}_{akcja}", args=[1])).status_code, 404)
        self.assertNotContains(self.client.get(reverse("homebase:pokoje")), "/usun/")
