from django.test import SimpleTestCase
from datetime import timedelta

from django.utils import timezone

from tests.pomocnicze import StronyMixin


def _za(dni):
    return (timezone.localdate() + timedelta(days=dni)).strftime("%Y-%m-%d")


class WiedzaStronyTest(StronyMixin, SimpleTestCase):
    strony = [
        "wiedza:index",
        ("wiedza:sciezka", ["sieci"]),
        ("wiedza:sciezka", ["linux"]),
        *[("wiedza:certyfikat", [s]) for s in ["ccna", "lpic1", "secplus", "az104", "rhce"]],
        ("wiedza:samoocena", ["ccna"]),
        "wiedza:umiejetnosci",
        "wiedza:platformy",
        "wiedza:homelab",
        "wiedza:runbooki",
    ]
    fragmenty = [
        ("wiedza:samoocena", ["az104"]),
        ("wiedza:sesja", ["ccna"]),
        ("wiedza:egzamin_probny", ["ccna"]),
        ("wiedza:rejestracja", ["ccna"]),
        ("wiedza:wynik", ["rhce"]),
        "wiedza:dowod",
        ("wiedza:runbook", [1]),
        "wiedza:runbook_dodaj",
    ]

    @property
    def posty(self):
        samo = {f"z_{i}": "3" for i in range(1, 10)}
        samo["z_4"] = "1"
        probny = {"data": _za(-1), **{f"d_{i}": "90" for i in range(6)}}
        return [
            (("wiedza:samoocena", ["ccna"]), samo, "Słabe zagadnienia"),
            (("wiedza:samoocena", ["ccna"]), {}, "To pole jest wymagane"),
            (("wiedza:sesja", ["ccna"]), {"data": _za(1), "godz_od": "18:00", "godz_do": "20:00", "temat": "OSPF"}, "Zapis niezaimplementowany"),
            (("wiedza:sesja", ["ccna"]), {"data": _za(-2), "godz_od": "18:00", "godz_do": "17:00", "temat": "OSPF"}, "Sesja nie może być w przeszłości"),
            (("wiedza:egzamin_probny", ["ccna"]), probny, "Gotowy? Tak"),
            (("wiedza:egzamin_probny", ["ccna"]), {**probny, "d_2": "50"}, "Gotowy? Nie"),
            (("wiedza:rejestracja", ["ccna"]), {"termin": f"{_za(30)}T09:00", "tryb": "online"}, "Egzamin trafi do kalendarza"),
            (("wiedza:rejestracja", ["ccna"]), {"termin": f"{_za(-3)}T09:00", "tryb": "online"}, "musi być w przyszłości"),
            (("wiedza:wynik", ["rhce"]), {"wynik": "zdany", "procent": "85"}, "Certyfikat: przypomnienia"),
            (("wiedza:wynik", ["rhce"]), {"wynik": "niezdany", "procent": "55", "termin_poprawki": _za(30)}, "Raport: poprawka"),
            (("wiedza:wynik", ["rhce"]), {"wynik": "niezdany", "procent": "55"}, "Podaj termin poprawki"),
            (("wiedza:wynik", ["rhce"]), {"wynik": "zdany", "procent": "40"}, "poniżej progu"),
            (("wiedza:dowod", []), {"umiejetnosc": "Ansible", "poziom": "4", "dowod": "Playbook VPS"}, "Zapis niezaimplementowany"),
            (("wiedza:runbook_dodaj", []), {"tytul": "X", "incydent": "Y", "kroki": "jeden", "zrodlo": "praca"}, "co najmniej dwóch kroków"),
            (("wiedza:runbook_dodaj", []), {"tytul": "X", "incydent": "Y", "kroki": "a\nb", "zrodlo": "praca"}, "Zapis niezaimplementowany"),
        ]

    def test_alert_wersji_ccna(self):
        from django.urls import reverse

        r = self.client.get(reverse("wiedza:certyfikat", args=["ccna"]))
        self.assertContains(r, "Wersja egzaminu wkrótce wycofywana")
        self.assertContains(r, "Słabe zagadnienia")

    def test_nieznany_certyfikat_404(self):
        from django.urls import reverse

        self.assertEqual(self.client.get(reverse("wiedza:certyfikat", args=["xyz"])).status_code, 404)
