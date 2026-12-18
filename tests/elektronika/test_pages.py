from django.test import SimpleTestCase
from django.urls import reverse

from tests.pomocnicze import StronyMixin


class ElektronikaStronyTest(StronyMixin, SimpleTestCase):
    strony = [
        "elektronika:index",
        "elektronika:sprzet",
        ("elektronika:sprzet", [], "?typ=siec"),
        ("elektronika:karta", [1]),  # z przedmiotem i gwarancją w magazynie
        ("elektronika:karta", [2]),  # bez przedmiotu
        "elektronika:urzadzenie_dodaj",
        ("elektronika:urzadzenie_edytuj", [1]),
        "elektronika:serwis",
        ("elektronika:serwis_dodaj", [1]),
        ("elektronika:serwis_wykonano", [1]),
        "elektronika:diy",
        "elektronika:diy_dodaj",
        "elektronika:do_kupienia",
        "elektronika:wishlist_dodaj",
    ]
    fragmenty = [
        ("elektronika:sprzet", [], "?typ=komputer"),
        ("elektronika:serwis_dodaj", [4]),
        ("elektronika:serwis_wykonano", [5]),
        ("elektronika:diy", [], "?status=zrobione"),
    ]
    posty = [
        (("elektronika:urzadzenie_dodaj", []),
         {"nazwa": "Tablet", "typ": "peryferia", "model": "X", "specyfikacja": "RAM: 8 GB\nEkran: 11\""},
         "Zapis niezaimplementowany (backend)"),
        (("elektronika:urzadzenie_dodaj", []),
         {"nazwa": "Tablet", "typ": "peryferia", "model": "X", "specyfikacja": "bez dwukropka"}, "brak dwukropka"),
        (("elektronika:urzadzenie_edytuj", [4]),
         {"nazwa": "Router", "typ": "siec", "model": "AX55", "konfiguracja": "hasło: tajne123"}, "Nie zapisuj haseł"),
        (("elektronika:serwis_dodaj", [1]),
         {"rodzaj": "czyszczenie", "opis": "Wentylator", "powtarzaj": "on", "co_ile_dni": "180"},
         "Zapis niezaimplementowany"),
        (("elektronika:serwis_dodaj", [1]), {"rodzaj": "czyszczenie", "opis": "Wentylator", "powtarzaj": "on"},
         "Podaj, co ile dni"),
        (("elektronika:serwis_wykonano", [1]), {"data": "2026-01-02"}, "Zapis niezaimplementowany"),
        (("elektronika:serwis_wykonano", [1]), {"data": "2099-01-01"}, "nie może być w przyszłości"),
        (("elektronika:diy_dodaj", []), {"nazwa": "Lampka", "status": "pomysl", "czesci": "+LED\nZasilacz"},
         "Zapis niezaimplementowany"),
        (("elektronika:diy_dodaj", []), {"status": "pomysl"}, "To pole jest wymagane"),
        (("elektronika:wishlist_dodaj", []), {"nazwa": "Mysz", "priorytet": "niski", "linki": "https://sklep.example/m"},
         "Zapis niezaimplementowany"),
        (("elektronika:wishlist_dodaj", []), {"nazwa": "Mysz", "priorytet": "niski", "linki": "nie-link"},
         "Niepoprawny link"),
    ]

    def test_karta_laczy_z_magazynem(self):
        r = self.client.get(reverse("elektronika:karta", args=[1]))
        self.assertContains(r, reverse("magazyn:karta", args=[5]))
        self.assertContains(r, reverse("rzeczy_okresowe:index"))

    def test_nieistniejace_404(self):
        self.assertEqual(self.client.get(reverse("elektronika:karta", args=[999])).status_code, 404)
