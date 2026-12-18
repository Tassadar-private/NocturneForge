from django.test import SimpleTestCase
from django.urls import reverse
from django.utils import timezone

from tests.pomocnicze import StronyMixin

KROKI = ["sprawdzenie", "dokup", "mycie", "nastawienie", "kontrola", "fermentuj-dalej", "za-kwasna",
         "rozlanie", "druga-fermentacja", "lodowka", "scoby", "wylej"]


class ProjektyStronyTest(StronyMixin, SimpleTestCase):
    strony = [
        "projekty:index",
        "projekty:kombucza",
        "projekty:dziennik",
        *[("projekty:krok", [k]) for k in KROKI],
    ]
    fragmenty = [
        ("projekty:partia", [3]),
        ("projekty:partia", [1]),
        ("projekty:podpowiedz", [], "?ph=3.1&zapach=octowy&wyglad=nowy_scoby&smak=ok"),
        ("projekty:podpowiedz", [], "?ph=4.5"),
        ("projekty:podpowiedz", [], "?ph=abc"),
    ]

    @property
    def posty(self):
        dzis = f"{timezone.localdate():%Y-%m-%d}"
        pomiar = {"data": dzis, "dzien": "9", "ph": "3.1", "temp_c": "22", "zapach": "octowy", "wyglad": "nowy_scoby",
                  "smak": "ok"}
        return [
            (("projekty:krok", ["kontrola"]), pomiar, "Rozlanie"),
            (("projekty:krok", ["kontrola"]), {**pomiar, "wyglad": "plesn"}, "Wylej płyn i SCOBY"),
            (("projekty:krok", ["kontrola"]), {**pomiar, "dzien": "3"}, "Smak oceniamy od dnia 7"),
            (("projekty:krok", ["nastawienie"]),
             {"data": dzis, "herbata": "czarna", "cukier_g": "80", "objetosc_l": "1.0", "ph_startowe": "3.9",
              "temp_c": "22"}, "Zapis niezaimplementowany (backend)"),
            (("projekty:krok", ["nastawienie"]),
             {"data": dzis, "herbata": "czarna", "cukier_g": "80", "objetosc_l": "1.0", "ph_startowe": "4.5",
              "temp_c": "22"}, "musi być ≤ 4,0"),
            (("projekty:krok", ["mycie"]), {"sloik": "on"}, "To pole jest wymagane"),
            (("projekty:krok", ["mycie"]), {"sloik": "on", "lyzki": "on", "butelki": "on"}, "Zapis niezaimplementowany"),
            (("projekty:krok", ["dokup"]), {"pozycje": ["pH-metr / paski"]}, "Zapis niezaimplementowany"),
            (("projekty:krok", ["lodowka"]), {"data": "2027-01-01", "spozyc_do": "2027-03-01"}, "Najwyżej 30 dni"),
            (("projekty:krok", ["rozlanie"]), {"data": dzis, "liczba_butelek": "3", "wolne_miejsce": "on"},
             "Zapis niezaimplementowany"),
            (("projekty:krok", ["wylej"]), {"powod": "pleśń", "wyparzone": "on"}, "Zapis niezaimplementowany"),
        ]

    def test_nieznany_krok_404(self):
        self.assertEqual(self.client.get(reverse("projekty:krok", args=["nie-ma"])).status_code, 404)
