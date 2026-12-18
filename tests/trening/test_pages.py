from django.test import SimpleTestCase
from django.utils import timezone

from tests.pomocnicze import StronyMixin


class TreningStronyTest(StronyMixin, SimpleTestCase):
    strony = [
        "trening:index",
        "trening:cel",
        "trening:regeneracja",
        "trening:plan",
        ("trening:plan", [], "?typ=sila"),
        "trening:zmien_plan",
        "trening:log",
        "trening:log_dodaj",
        "trening:pomiary",
        "trening:postep",
    ]
    fragmenty = [
        ("trening:plan", [], "?typ=cardio"),
        ("trening:log", [], "?typ=mobilnosc"),
        ("trening:log_wpis", [6]),
    ]

    @property
    def posty(self):
        dzis = f"{timezone.localdate():%Y-%m-%d}"
        return [
            ("trening:log_dodaj", {"data": dzis, "typ": "sila", "czas_min": "60",
                                   "cwiczenia": "Przysiad; 5x5; 80\nPodciąganie; 4x6", "samopoczucie": "4"},
             "Zapis niezaimplementowany (backend)"),
            ("trening:log_dodaj", {"data": dzis, "typ": "sila", "czas_min": "60", "cwiczenia": "przysiad dużo",
                                   "samopoczucie": "4"}, "Nie rozpoznano formatu"),
            ("trening:log_dodaj", {"data": "2099-01-01", "typ": "sila", "czas_min": "60",
                                   "cwiczenia": "Przysiad; 5x5", "samopoczucie": "4"}, "z przyszłości"),
            ("trening:cel", {"typ": "sila", "opis": "x", "termin": "2099-01-01", "treningi_w_tygodniu": "4",
                             "kcal": "2600", "bialko_g": "160", "tluszcz_g": "80", "wegle_g": "290"},
             "Zapis niezaimplementowany"),
            ("trening:cel", {"typ": "sila", "opis": "x", "termin": "2099-01-01", "treningi_w_tygodniu": "4",
                             "kcal": "1500", "bialko_g": "160", "tluszcz_g": "80", "wegle_g": "290"},
             "różnica ponad 10%"),
            ("trening:pomiary", {"data": dzis, "waga_kg": "82", "obwod_pasa_cm": "88", "tetno_spoczynkowe": "61"},
             "Zapis niezaimplementowany"),
            ("trening:pomiary", {"data": dzis, "waga_kg": "10", "obwod_pasa_cm": "88", "tetno_spoczynkowe": "61"},
             "większa lub równa 30"),
            ("trening:regeneracja", {"data": dzis, "sen_h": "7.5", "jakosc_snu": "4", "zakwasy": "1"},
             "Zapis niezaimplementowany"),
            ("trening:zmien_plan", {"dzien": "1", "typ": "cardio", "powod": "wolny bieg"}, "Podaj nazwę treningu"),
            ("trening:zmien_plan", {"dzien": "1", "typ": "cardio", "nazwa": "Tempo", "godzina": "18:00",
                                    "powod": "wolny bieg"}, "Zapis niezaimplementowany"),
        ]
