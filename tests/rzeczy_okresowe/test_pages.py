from django.test import SimpleTestCase
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from tests.pomocnicze import StronyMixin


def _jutro():
    return (timezone.localdate() + timedelta(days=1)).strftime("%Y-%m-%d")


POWIAZANIA = {"nazwa": "Test", "dni_wczesniej": "3", "eskalacja": "brak"}


class RzeczyOkresoweStronyTest(StronyMixin, SimpleTestCase):
    strony = [
        "rzeczy_okresowe:index",
        "rzeczy_okresowe:dodaj",
        ("rzeczy_okresowe:dodaj_rodzaj", ["zdrowie"]),
        *[("rzeczy_okresowe:dodaj_form", ["dom", r]) for r in ["staly", "odstep", "licznik", "waznosc", "sezon", "zapas"]],
        "rzeczy_okresowe:leki",
        ("rzeczy_okresowe:lek", [1]),
        "rzeczy_okresowe:szablony",
        ("rzeczy_okresowe:szablon", [1]),
        ("rzeczy_okresowe:szablon", [1], "?data=2027-02-10"),
        "rzeczy_okresowe:nawyki",
        "rzeczy_okresowe:koszty",
        ("rzeczy_okresowe:koszty", [], "?rok=2026"),
    ]
    fragmenty = [
        ("rzeczy_okresowe:zadanie", [1]),
        ("rzeczy_okresowe:akcja", [2]),
        ("rzeczy_okresowe:dawka", [1], "?godz=20:00"),
        ("rzeczy_okresowe:szablon", [2], "?data=2027-03-01"),
        "rzeczy_okresowe:nawyk_dodaj",
        ("rzeczy_okresowe:koszty", [], "?rok=2027"),
    ]

    @property
    def posty(self):
        return [
            (("rzeczy_okresowe:akcja", [1]), {"akcja": "zrobione"}, "Następny termin"),
            (("rzeczy_okresowe:akcja", [1]), {"akcja": "pomin"}, "Pominięcie trafi do historii"),
            (("rzeczy_okresowe:akcja", [1]), {"akcja": "przeloz", "nowa_data": _jutro()}, "Zapis niezaimplementowany (backend)"),
            (("rzeczy_okresowe:akcja", [1]), {"akcja": "przeloz"}, "Podaj nową datę"),
            (("rzeczy_okresowe:dodaj_form", ["finanse", "staly"]),
             {**POWIAZANIA, "dzien_miesiaca": "10", "co_ile_miesiecy": "1"}, "Zapis niezaimplementowany (backend)"),
            (("rzeczy_okresowe:dodaj_form", ["finanse", "staly"]),
             {**POWIAZANIA, "dzien_miesiaca": "40", "co_ile_miesiecy": "1"}, "Upewnij się"),
            (("rzeczy_okresowe:dodaj_form", ["dokumenty", "waznosc"]),
             {**POWIAZANIA, "data_wygasniecia": "2000-01-01"}, "musi być w przyszłości"),
            (("rzeczy_okresowe:dodaj_form", ["auto", "sezon"]),
             {**POWIAZANIA, "okno_od": "2027-04-30", "okno_do": "2027-04-01"}, "Koniec okna przed początkiem"),
            (("rzeczy_okresowe:dodaj_form", ["dom", "zapas"]),
             {**POWIAZANIA, "przedmiot_magazyn": "2", "zuzycie_dzienne": "0.08", "prog_dni": "5"}, "Zapis niezaimplementowany"),
            (("rzeczy_okresowe:dodaj_form", ["auto", "licznik"]),
             {**POWIAZANIA, "co_ile": "15000", "jednostka": "km", "stan_obecny": "142300"}, "Zapis niezaimplementowany"),
            (("rzeczy_okresowe:dawka", [1]), {"decyzja": "przyjete", "godzina": "20:00"}, "Zapas po przyjęciu"),
            (("rzeczy_okresowe:dawka", [1]), {"decyzja": "pozniej", "godzina": "20:00", "za_ile_min": "15"}, "Ponowne przypomnienie za 15 min"),
            (("rzeczy_okresowe:nawyk_dodaj", []), {"nazwa": "Medytacja", "cel_tygodniowy": "5"}, "Zapis niezaimplementowany"),
            (("rzeczy_okresowe:nawyk_dodaj", []), {"nazwa": "Medytacja", "cel_tygodniowy": "9"}, "Upewnij się"),
        ]

    def test_leki_bez_nazwy_w_listach(self):
        r = self.client.get(reverse("rzeczy_okresowe:index"))
        self.assertContains(r, "Lek A")
        self.assertNotContains(r, "zaszyfrowane")
        r = self.client.get(reverse("rzeczy_okresowe:leki"))
        self.assertNotContains(r, "zaszyfrowane")

    def test_nieznana_kategoria_404(self):
        self.assertEqual(self.client.get(reverse("rzeczy_okresowe:dodaj_rodzaj", args=["xyz"])).status_code, 404)
        self.assertEqual(self.client.get(reverse("rzeczy_okresowe:dodaj_form", args=["dom", "xyz"])).status_code, 404)
