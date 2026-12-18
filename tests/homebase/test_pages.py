from django.test import SimpleTestCase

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
        ("homebase:kontakty_dodaj", {"nazwa": "Hydraulik", "rola": "serwis"}, "Podaj telefon albo e-mail"),
        ("homebase:kontakty_dodaj", {"nazwa": "Hydraulik", "rola": "serwis", "telefon": "600 100 200"}, "Zapis niezaimplementowany"),
        ("homebase:pokoje_dodaj", {"nazwa": "Komoda", "poziom": "szafa", "rodzic": "7"}, "Zapis niezaimplementowany"),
    ]
