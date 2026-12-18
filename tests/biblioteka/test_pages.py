from django.test import SimpleTestCase
from django.urls import reverse

from tests.pomocnicze import HX, StronyMixin

ZAPIS = {"status": "chce", "priorytet": "2", "kto_polecil": ""}


class BibliotekaStronyTest(StronyMixin, SimpleTestCase):
    strony = [
        "biblioteka:index",
        ("biblioteka:lista", ["ksiazki"]),
        ("biblioteka:lista", ["filmy"]),
        ("biblioteka:lista", ["gry"], "?status=w_trakcie"),
        "biblioteka:dodaj_ksiazke",
        "biblioteka:dodaj_ekran",
        "biblioteka:dodaj_film",
        "biblioteka:dodaj_serial",
        "biblioteka:dodaj_gre",
        "biblioteka:szukaj_ksiazek",
        ("biblioteka:szukaj_ksiazek", [], "?gatunek=sci-fi&strony_max=600"),
        "biblioteka:szukaj_ekran",
        ("biblioteka:szukaj_ekran", [], "?rodzaj=serial&zakonczony=tak"),
        "biblioteka:szukaj_gier",
        ("biblioteka:szukaj_gier", [], "?tryb=coop&platforma=PC"),
        "biblioteka:polecanie",
        ("biblioteka:polecanie", [], "?dla_kogo=Anna&kategoria=filmy"),
        "biblioteka:statystyki",
    ]
    fragmenty = [
        ("biblioteka:pozycja", [1]),
        ("biblioteka:pozycja", [20]),
        ("biblioteka:pozycja", [33]),
        ("biblioteka:postep", [1]),
        ("biblioteka:postep", [20]),
        ("biblioteka:postep", [30]),
        ("biblioteka:lista", ["ksiazki"], "?status=chce"),
        ("biblioteka:szukaj_ekran", [], "?rodzaj=film&dlugosc_max=120"),
        ("biblioteka:szukaj_gier", [], "?czas_max=30"),
        ("biblioteka:polecanie", [], "?dla_kogo=Piotr"),
    ]
    posty = [
        (("biblioteka:dodaj_ksiazke", []), {**ZAPIS, "typ": "ksiazka", "isbn": "978-0-306-40615-7", "tytul": "Diuna",
                                            "autor": "Herbert"}, "Zapis niezaimplementowany"),
        (("biblioteka:dodaj_ksiazke", []), {**ZAPIS, "typ": "ksiazka", "isbn": "1234567890123", "tytul": "X", "autor": "Y"},
         "Nieprawidłowy ISBN"),
        (("biblioteka:dodaj_film", []), {**ZAPIS, "tytul": "Film", "tmdb_id": "123", "rok": "2020"}, "Zapis niezaimplementowany"),
        (("biblioteka:dodaj_film", []), {**ZAPIS, "tytul": "Film", "rok": "3000"}, "Rok zbyt odległy"),
        (("biblioteka:dodaj_serial", []), {**ZAPIS, "tytul": "S", "sezony": "2", "sezon": "3"}, "Sezon większy niż liczba sezonów"),
        (("biblioteka:dodaj_serial", []), {**ZAPIS, "tytul": "S", "sezony": "2", "sezon": "1", "odcinek": "3"}, "Zapis niezaimplementowany"),
        (("biblioteka:dodaj_gre", []), {**ZAPIS, "tytul": "G", "platformy": ["PC"], "tryby": ["coop"]}, "Zapis niezaimplementowany"),
        (("biblioteka:dodaj_gre", []), {**ZAPIS, "tytul": "G"}, "To pole jest wymagane"),
        (("biblioteka:postep", [1]), {"strona": "400", "status": "w_trakcie"}, "Zapis niezaimplementowany"),
        (("biblioteka:postep", [1]), {"strona": "704", "status": "ukonczone"}, "Oceń ukończoną pozycję"),
        (("biblioteka:postep", [20]), {"sezon": "2", "odcinek": "5", "status": "w_trakcie"}, "Śledzenie nowych odcinków"),
        (("biblioteka:postep", [30]), {"godziny": "70", "procent": "60", "status": "w_trakcie"}, "Zapis niezaimplementowany"),
    ]

    def test_przelacznik_film_serial(self):
        r = self.client.get(reverse("biblioteka:szukaj_ekran") + "?rodzaj=film", **HX)
        self.assertContains(r, "Obsada")
        self.assertNotContains(r, "Maks. sezonów")
        self.assertNotContains(r, "Severance")
        r = self.client.get(reverse("biblioteka:szukaj_ekran") + "?rodzaj=serial", **HX)
        self.assertContains(r, "Maks. sezonów")
        self.assertNotContains(r, "Obsada")
        self.assertContains(r, "Severance")

    def test_nieznana_kategoria_404(self):
        self.assertEqual(self.client.get(reverse("biblioteka:lista", args=["xyz"])).status_code, 404)
