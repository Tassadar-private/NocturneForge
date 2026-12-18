from django.test import SimpleTestCase
from django.urls import reverse
from django.utils import timezone

from tests.pomocnicze import StronyMixin


class WycieczkiStronyTest(StronyMixin, SimpleTestCase):
    strony = [
        "wycieczki:index",
        "wycieczki:pomysl",
        *[(n, [i]) for i in (1, 2, 3) for n in ("wycieczki:wyjazd", "wycieczki:planowanie", "wycieczki:plan_dnia",
                                                "wycieczki:pakowanie", "wycieczki:po_wyjezdzie",
                                                "wycieczki:rozliczenie")],
        "wycieczki:ocena_wybor",
        ("wycieczki:ocena", ["restauracja"]),
        ("wycieczki:ocena", ["miejsce"], "?miejsce=3"),
        "wycieczki:baza",
        ("wycieczki:baza", [], "?miasto=Kraków&min_ocena=8&wrocilbym=tak"),
        *[("wycieczki:miejsce", [i]) for i in (1, 2, 7)],
        ("wycieczki:uzyj", [1]),
        ("wycieczki:uzyj", [2]),
        "wycieczki:kalibracja",
    ]
    fragmenty = [
        "wycieczki:skala",
        ("wycieczki:baza", [], "?typ=miejsce"),
        ("wycieczki:baza", [], "?min_ocena=abc"),
        ("wycieczki:miejsce", [1], "?dziala=tak"),
        ("wycieczki:miejsce", [2], "?dziala=tak"),
        ("wycieczki:miejsce", [2], "?dziala=nie"),
        ("wycieczki:zamknij", [4]),
    ]

    @property
    def posty(self):
        dzis = f"{timezone.localdate():%Y-%m-%d}"
        od = timezone.localdate() + timezone.timedelta(days=11)
        ocena = {"miejsce": "1", "ocena": "8", "wrocilbym": "tak", "data": dzis, "sezon": "zima",
                 "k_jedzenie": "8", "k_obsluga": "7", "k_wnetrze": "7", "k_cena_jakosc": "8"}
        return [
            ("wycieczki:pomysl", {"nazwa": "Toruń", "miasto": "Toruń"}, "Zapis niezaimplementowany (backend)"),
            ("wycieczki:pomysl", {"miasto": "Toruń"}, "To pole jest wymagane"),
            (("wycieczki:planowanie", [1]), {"od": "2027-05-03", "do": "2027-05-01", "budzet": "1000"},
             "Koniec wyjazdu przed początkiem"),
            (("wycieczki:planowanie", [1]), {"od": "2027-05-01", "do": "2027-05-03", "budzet": "1000"},
             "Zapis niezaimplementowany"),
            (("wycieczki:plan_dnia", [1]), {"dzien": "2030-01-01", "godzina": "10:00", "nazwa": "x"},
             "Dzień spoza wyjazdu"),
            (("wycieczki:plan_dnia", [1]), {"dzien": f"{od:%Y-%m-%d}", "godzina": "10:00", "nazwa": "Wawel",
                                            "miejsce": "3"}, "Zapis niezaimplementowany"),
            (("wycieczki:pakowanie", [1]), {"spakowane": ["Dowód osobisty"]}, "Zapis niezaimplementowany"),
            (("wycieczki:po_wyjezdzie", [3]), {"notatki": "Super."}, "Zapis niezaimplementowany"),
            (("wycieczki:rozliczenie", [1]), {"koszt_transport": "300"}, "To pole jest wymagane"),
            (("wycieczki:rozliczenie", [3]), {"koszt_transport": "342.50", "koszt_nocleg": "640",
                                              "koszt_jedzenie": "512", "koszt_atrakcje": "190"},
             "Zapis niezaimplementowany"),
            (("wycieczki:ocena", ["restauracja"]), ocena, "Zapis niezaimplementowany (backend)"),
            (("wycieczki:ocena", ["restauracja"]), {**ocena, "miejsce": ""}, "Wybierz miejsce z bazy albo wpisz nowe"),
            (("wycieczki:ocena", ["restauracja"]), {**ocena, "k_jedzenie": "11"}, "mniejsza lub równa 10"),
            (("wycieczki:ocena", ["restauracja"]), {**ocena, "place_id": "zły id!"}, "Nieprawidłowy format Place ID"),
            (("wycieczki:ocena", ["miejsce"]), {"nowe_miejsce": "Kopiec", "miasto": "Kraków", "ocena": "7",
                                               "wrocilbym": "moze", "data": dzis, "sezon": "zima",
                                               "k_atrakcyjnosc": "7", "k_tlok": "5", "k_dojazd": "6", "k_cena": "9",
                                               "k_czas": "7"}, "Zapis niezaimplementowany"),
            (("wycieczki:zamknij", [4]), {}, "Potwierdź, że miejsce jest zamknięte"),
            (("wycieczki:zamknij", [4]), {"potwierdzenie": "on"}, "Zapis niezaimplementowany"),
            (("wycieczki:uzyj", [1]), {"wyjazd": "1", "dzien": f"{od:%Y-%m-%d}", "godzina": "13:00"},
             "najpierw sprawdź"),
            (("wycieczki:uzyj", [2]), {"wyjazd": "1", "dzien": f"{od:%Y-%m-%d}", "godzina": "13:00"},
             "Zapis niezaimplementowany"),
            ("wycieczki:kalibracja", {"miejsce": "2", "ocena": "8"}, "Zapis niezaimplementowany"),
            ("wycieczki:kalibracja", {"miejsce": "2"}, "To pole jest wymagane"),
        ]

    def test_404(self):
        for url in (reverse("wycieczki:wyjazd", args=[99]), reverse("wycieczki:ocena", args=["kino"]),
                    reverse("wycieczki:miejsce", args=[99])):
            self.assertEqual(self.client.get(url).status_code, 404, url)
