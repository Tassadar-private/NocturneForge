from django.test import SimpleTestCase
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from tests.pomocnicze import HX, StronyMixin

ZAPIS = "Zapis niezaimplementowany"


def _dzis():
    return f"{timezone.localdate():%Y-%m-%d}"


def _m():
    return f"{timezone.localdate():%Y-%m}"


class FinanseStronyTest(StronyMixin, SimpleTestCase):
    strony = [
        "finanse:index", ("finanse:index", [], "?m=2027-02"), "finanse:przychody", "finanse:budzet",
        ("finanse:budzet", [], "?m=zle"), "finanse:stale", "finanse:subskrypcje", "finanse:vps",
        "finanse:zmienne", ("finanse:zmienne", [], "?kategoria=Jedzenie"), "finanse:oszczednosci",
        "finanse:miesiac", ("finanse:miesiac", [], "?m=2026-02"), "finanse:rok", ("finanse:rok", [], "?r=2025"),
        ("finanse:rok", [], "?r=abc"), "finanse:transakcje", ("finanse:transakcje", [], "?typ=staly&zrodlo=bank"),
        "finanse:transakcja_dodaj", ("finanse:transakcja_dodaj", [], "?typ=przychod"),
    ]
    fragmenty = [
        ("finanse:przychody", [], "?m=2027-01"), ("finanse:budzet", [], "?m=2027-01"),
        ("finanse:miesiac", [], "?m=2026-12"), ("finanse:zmienne", [], "?kategoria=Transport"),
        ("finanse:transakcje", [], "?typ=przychod"),
        ("finanse:formularz", ["transakcja"]), ("finanse:formularz", ["transakcja"], "?typ=zmienny"),
        ("finanse:formularz", ["subskrypcja"]), ("finanse:formularz", ["vps"], "?budzet=120"),
        ("finanse:formularz", ["cel"]),
    ]

    @property
    def posty(self):
        jutro = f"{timezone.localdate() + timedelta(days=1):%Y-%m-%d}"
        tr = {"typ": "zmienny", "kwota": "12.50", "data": _dzis(), "kategoria": "Jedzenie", "zrodlo": "reczne"}
        return [
            (("finanse:formularz", ["transakcja"]), tr, ZAPIS),
            (("finanse:formularz", ["transakcja"]), {**tr, "kwota": "0"}, "Upewnij się"),
            (("finanse:formularz", ["transakcja"]), {**tr, "typ": "przychod"}, "dotyczy wydatków"),
            ("finanse:transakcja_dodaj", tr, ZAPIS),
            ("finanse:transakcja_dodaj", {**tr, "kategoria": "xxx"}, "Wybierz poprawną wartość"),
            (("finanse:formularz", ["subskrypcja"]), {"nazwa": "N", "kwota": "10", "okres": "mies.", "nastepna": jutro,
                                                      "kategoria": "Rozrywka"}, ZAPIS),
            (("finanse:formularz", ["subskrypcja"]), {"nazwa": "N", "okres": "mies."}, "To pole jest wymagane"),
            (("finanse:formularz", ["vps"]), {"budzet": "150", "prog_procent": "90"}, ZAPIS),
            (("finanse:formularz", ["vps"]), {"budzet": "150", "prog_procent": "10"}, "Upewnij się"),
            (("finanse:formularz", ["cel"]), {"nazwa": "Auto", "cel": "1000", "zebrane": "100"}, ZAPIS),
            (("finanse:formularz", ["cel"]), {"nazwa": "Auto", "cel": "1000", "zebrane": "5000"}, "większe niż kwota"),
            ("finanse:budzet", {"miesiac": _m(), "plan_Jedzenie": "1000", "plan_Mieszkanie": "2000", "plan_Transport": "300",
                                "plan_Rozrywka": "200", "plan_Elektronika": "300", "plan_Wyjazdy": "400",
                                "plan_Subskrypcje": "100"}, ZAPIS),
            ("finanse:budzet", {"miesiac": _m(), "plan_Jedzenie": "-5"}, "To pole jest wymagane"),
        ]

    def test_paragon_typ(self):
        url = reverse("finanse:formularz", args=["transakcja"])
        tr = {"typ": "zmienny", "kwota": "12.50", "data": _dzis(), "kategoria": "Jedzenie", "zrodlo": "reczne"}
        r = self.client.post(url, {**tr, "paragon": SimpleUploadedFile("p.exe", b"x")}, **HX)
        self.assertContains(r, "Dozwolone: PDF, JPG, PNG")
        r = self.client.post(url, {**tr, "paragon": SimpleUploadedFile("p.pdf", b"%PDF")}, **HX)
        self.assertContains(r, ZAPIS)

    def test_alert_vps(self):
        self.assertContains(self.client.get(reverse("finanse:vps")), "Alert budżetu")
        self.assertContains(self.client.get(reverse("finanse:index")), 'role="alert"')

    def test_kwoty_pln(self):
        r = self.client.get(reverse("finanse:przychody"))
        self.assertContains(r, "zł")
        self.assertContains(r, "Razem")

    def test_wykres_ma_tekst_dla_czytnikow(self):
        self.assertContains(self.client.get(reverse("finanse:budzet")), "% planu")

    def test_nieznany_formularz_404(self):
        self.assertEqual(self.client.get(reverse("finanse:formularz", args=["x"])).status_code, 404)

    def test_podmenu(self):
        self.assertContains(self.client.get(reverse("finanse:vps")), 'aria-current="page">Wydatki stałe')
