from django.test import SimpleTestCase
from datetime import timedelta

from django.utils import timezone

from tests.pomocnicze import StronyMixin


def _jutro():
    return f"{timezone.localdate() + timedelta(days=1):%Y-%m-%d}"


class NieruchomoscStronyTest(StronyMixin, SimpleTestCase):
    strony = [
        "nieruchomosc:index",
        "nieruchomosc:obecne",
        "nieruchomosc:usterki",
        ("nieruchomosc:usterki", [], "?mieszkanie=2&status=zgloszone"),
        "nieruchomosc:wynajem",
        ("nieruchomosc:mieszkanie", [2]),
        ("nieruchomosc:mieszkanie", [3]),
        ("nieruchomosc:mieszkanie", [4]),  # niewynajęte → szukanie najemcy
        ("nieruchomosc:wplaty", [2]),
        ("nieruchomosc:najem", [2]),
        ("nieruchomosc:najem", [4]),
        "nieruchomosc:oferty",
        "nieruchomosc:kalkulator",
        ("nieruchomosc:kalkulator", [], "?cena=500000&metraz=40&czynsz_rynkowy=2800&koszty_miesieczne=600&miesiace_najmu=11"),
        ("nieruchomosc:oferta", [1]),
        ("nieruchomosc:oferta", [4]),
        ("nieruchomosc:ogledziny", [3]),
        ("nieruchomosc:zakup", [3]),
        "nieruchomosc:dom",
        ("nieruchomosc:dzialka", [1]),
        ("nieruchomosc:dzialka", [2]),
        "nieruchomosc:plan",
        "nieruchomosc:budowa",
        "nieruchomosc:przeprowadzka",
    ]
    fragmenty = [
        ("nieruchomosc:usterki", [], "?status=w_naprawie"),
        "nieruchomosc:usterki_dodaj",
        ("nieruchomosc:usterka", [2]),
        ("nieruchomosc:wplaty", [3], "?status=zalegle"),
        ("nieruchomosc:ogloszenie", [4]),
        ("nieruchomosc:przypomnij", [100]),
        ("nieruchomosc:oferty", [], "?status=nowa"),
        ("nieruchomosc:kalkulator", [], "?cena=500000&metraz=40&czynsz_rynkowy=2800&koszty_miesieczne=600&miesiace_najmu=11"),
        ("nieruchomosc:kalkulator", [], "?cena=abc"),
        ("nieruchomosc:oferta_odrzuc", [1]),
        ("nieruchomosc:dzialka_odrzuc", [2]),
        "nieruchomosc:budowa_dodaj",
    ]

    @property
    def posty(self):
        dzis = f"{timezone.localdate():%Y-%m-%d}"
        return [
            ("nieruchomosc:usterki_dodaj", {"mieszkanie": "1", "opis": "Kapie kran", "data": dzis}, "Zapis niezaimplementowany (backend)"),
            ("nieruchomosc:usterki_dodaj", {"mieszkanie": "1", "opis": "Kapie kran", "data": _jutro()}, "nie może być w przyszłości"),
            (("nieruchomosc:usterka", [1]), {"status": "w_naprawie"}, "Podaj, kto naprawia"),
            (("nieruchomosc:usterka", [1]), {"status": "zrobione", "kto_naprawia": "sam", "koszt": "20"}, "Zapis niezaimplementowany"),
            (("nieruchomosc:najem", [4]), {"najemca": "2", "czynsz": "2500", "dzien_platnosci": "10", "kaucja": "5000",
                                           "od": "2027-01-01", "do": "2027-12-31"}, "Zapis niezaimplementowany"),
            (("nieruchomosc:najem", [4]), {"najemca": "2", "czynsz": "2500", "dzien_platnosci": "10", "kaucja": "9000",
                                           "od": "2027-01-01", "do": "2026-12-31"}, "Koniec umowy musi być po jej początku"),
            (("nieruchomosc:ogloszenie", [4]), {"portal": "portal A", "cena": "2400", "opis": "Kawalerka"}, "Zapis niezaimplementowany"),
            (("nieruchomosc:przypomnij", [100]), {"kanal": "sms", "tresc": "Przypominam o czynszu"}, "Zapis niezaimplementowany"),
            (("nieruchomosc:ogledziny", [3]), {"data": dzis, "stan": "dobry", "decyzja": "kupuje"}, "sprawdź księgę wieczystą"),
            (("nieruchomosc:ogledziny", [3]), {"data": dzis, "stan": "dobry", "ksiega_ok": "on", "wspolnota_ok": "on",
                                               "decyzja": "kupuje"}, "Zapis niezaimplementowany"),
            (("nieruchomosc:zakup", [3]), {"cena_koncowa": "680000", "finansowanie": "kredyt", "notariusz": "Kancelaria X",
                                          "termin_aktu": _jutro()}, "Podaj wkład własny"),
            (("nieruchomosc:zakup", [3]), {"cena_koncowa": "680000", "finansowanie": "gotowka", "notariusz": "Kancelaria X",
                                          "termin_aktu": _jutro()}, "Zapis niezaimplementowany"),
            (("nieruchomosc:oferta_odrzuc", [1]), {"powod": "Za drogo"}, "Zapis niezaimplementowany"),
            (("nieruchomosc:dzialka_odrzuc", [2]), {}, "To pole jest wymagane"),
            ("nieruchomosc:budowa_dodaj", {"nazwa": "Elewacja", "koszt_plan": "60000"}, "Zapis niezaimplementowany"),
        ]
