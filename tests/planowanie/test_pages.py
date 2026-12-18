from django.test import SimpleTestCase
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from tests.pomocnicze import HX, StronyMixin

ZAPIS = "Zapis niezaimplementowany"


def _jutro():
    return f"{timezone.localdate() + timedelta(days=1):%Y-%m-%d}"


def _wczoraj():
    return f"{timezone.localdate() - timedelta(days=1):%Y-%m-%d}"


class PlanowanieStronyTest(StronyMixin, SimpleTestCase):
    strony = [
        "planowanie:index", "planowanie:cele", "planowanie:tydzien",
        ("planowanie:tydzien", [], "?od=2027-01-04"), ("planowanie:tydzien", [], "?od=zle"),
        "planowanie:dzis", "planowanie:inbox", "planowanie:kiedys", "planowanie:zadania",
        ("planowanie:zadania", [], "?priorytet=tydzien"), "planowanie:przeglad",
        "planowanie:kariera", "planowanie:cel_zawodowy", "planowanie:dokumenty",
        "planowanie:oferty", ("planowanie:oferty", [], "?zrodlo=polecenie"),
        ("planowanie:oferta", [1]), ("planowanie:oferta", [4]), ("planowanie:aplikuj", [1]),
        "planowanie:rekrutacje",
        ("planowanie:rekrutacja", [1]), ("planowanie:rekrutacja", [2]), ("planowanie:rekrutacja", [3]),
        ("planowanie:rekrutacja", [4]), ("planowanie:rekrutacja", [5]),
    ]
    fragmenty = [
        ("planowanie:tydzien", [], "?od=2027-01-11"),
        ("planowanie:zadania", [], "?priorytet=dzis"),
        "planowanie:inbox",
        ("planowanie:oferty", [], "?zrodlo=skrypt"),
        ("planowanie:inbox_priorytet", [1]),
    ] + [("planowanie:formularz", [k]) for k in
         ("cel", "zadanie", "inbox", "oferta", "odrzuc", "followup", "etap", "odmowa", "negocjacje", "decyzja")] + [
        ("planowanie:formularz", ["odrzuc"], "?oferta_id=1"),
        ("planowanie:formularz", ["zadanie"], "?priorytet=dzis"),
    ]

    @property
    def posty(self):
        return [
            (("planowanie:formularz", ["cel"]), {"poziom": "rok", "tytul": "X", "okres": "2027"}, ZAPIS),
            (("planowanie:formularz", ["cel"]), {"poziom": "kwartal", "tytul": "X", "okres": "2027-Q1"}, "wymaga celu nadrzędnego"),
            (("planowanie:formularz", ["zadanie"]), {"tytul": "Z", "priorytet": "tydzien"}, ZAPIS),
            (("planowanie:formularz", ["zadanie"]), {"tytul": "Z", "priorytet": "tydzien", "blok_w_kalendarzu": "on"}, "wymaga terminu"),
            (("planowanie:formularz", ["inbox"]), {"tekst": "coś"}, ZAPIS),
            (("planowanie:formularz", ["inbox"]), {}, "To pole jest wymagane"),
            (("planowanie:inbox_priorytet", [1]), {"id": "1", "priorytet": "dzis"}, ZAPIS),
            (("planowanie:inbox_priorytet", [1]), {"id": "1"}, "To pole jest wymagane"),
            ("planowanie:przeglad", {"przenies": ["5"], "notatka": "ok"}, ZAPIS),
            ("planowanie:przeglad", {"przenies": ["999"]}, "Wybierz poprawną wartość"),
            ("planowanie:cel_zawodowy", {"stanowisko": "DevOps", "branza": "IT", "widelki_od": "15000",
                                         "widelki_do": "20000", "tryb": "zdalnie"}, ZAPIS),
            ("planowanie:cel_zawodowy", {"stanowisko": "DevOps", "branza": "IT", "widelki_od": "20000",
                                         "widelki_do": "15000", "tryb": "zdalnie"}, "Górna granica"),
            (("planowanie:formularz", ["oferta"]), {"stanowisko": "S", "firma": "F", "zrodlo": "polecenie", "umowa": "B2B"}, ZAPIS),
            (("planowanie:formularz", ["oferta"]), {"stanowisko": "S", "firma": "F", "zrodlo": "xxx", "umowa": "B2B"}, "Wybierz poprawną wartość"),
            (("planowanie:formularz", ["odrzuc"]), {"oferta_id": "1", "powod": "za daleko"}, ZAPIS),
            (("planowanie:formularz", ["odrzuc"]), {"oferta_id": "1"}, "To pole jest wymagane"),
            (("planowanie:aplikuj", [1]), {"wersja_cv": "1", "data_wyslania": _wczoraj()}, ZAPIS),
            (("planowanie:aplikuj", [1]), {"wersja_cv": "1", "data_wyslania": _jutro()}, "nie może być w przyszłości"),
            (("planowanie:formularz", ["followup"]), {"rekrutacja_id": "1", "data": _jutro()}, ZAPIS),
            (("planowanie:formularz", ["followup"]), {"rekrutacja_id": "1", "data": _wczoraj()}, "w przeszłości"),
            (("planowanie:formularz", ["etap"]), {"rekrutacja_id": "2", "nazwa": "rozmowa HR", "data": "2027-01-10T10:00"}, ZAPIS),
            (("planowanie:formularz", ["etap"]), {"rekrutacja_id": "2", "nazwa": "rozmowa HR"}, "To pole jest wymagane"),
            (("planowanie:formularz", ["odmowa"]), {"rekrutacja_id": "4", "czego_zabraklo": "K8s"}, ZAPIS),
            (("planowanie:formularz", ["odmowa"]), {"rekrutacja_id": "4"}, "To pole jest wymagane"),
            (("planowanie:formularz", ["negocjacje"]), {"rekrutacja_id": "3", "wynagrodzenie": "18000", "umowa": "UoP",
                                                        "data_startu": _jutro()}, ZAPIS),
            (("planowanie:formularz", ["negocjacje"]), {"rekrutacja_id": "3", "wynagrodzenie": "18000", "umowa": "UoP",
                                                        "data_startu": _wczoraj()}, "w przyszłości"),
            (("planowanie:formularz", ["decyzja"]), {"rekrutacja_id": "3", "decyzja": "przyjmuje"}, ZAPIS),
            (("planowanie:formularz", ["decyzja"]), {"rekrutacja_id": "3", "decyzja": "moze"}, "Wybierz poprawną wartość"),
            (("planowanie:zadanie_zrobione", [1]), {}, ZAPIS),
        ]

    def test_nieznany_formularz_404(self):
        self.assertEqual(self.client.get(reverse("planowanie:formularz", args=["xyz"])).status_code, 404)

    def test_brak_oferty_404(self):
        self.assertEqual(self.client.get(reverse("planowanie:oferta", args=[999])).status_code, 404)
        self.assertEqual(self.client.get(reverse("planowanie:rekrutacja", args=[999])).status_code, 404)

    def test_podmenu_aria_current(self):
        r = self.client.get(reverse("planowanie:inbox"))
        self.assertContains(r, 'aria-current="page">Inbox')

    def test_dialog_ma_naglowek(self):
        r = self.client.get(reverse("planowanie:formularz", args=["cel"]), **HX)
        self.assertContains(r, 'id="nf-dialog-title"')

    def test_rekruter_skrocony(self):
        r = self.client.get(reverse("planowanie:rekrutacja", args=[1]))
        self.assertNotContains(r, "Zielińska")
