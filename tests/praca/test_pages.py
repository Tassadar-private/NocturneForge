from django.test import SimpleTestCase
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from tests.pomocnicze import HX, StronyMixin

ZAPIS = "Zapis niezaimplementowany"


class PracaStronyTest(StronyMixin, SimpleTestCase):
    strony = [
        "praca:index", "praca:r2m", ("praca:r2m", [], "?obszar=siec"), ("praca:r2m", [], "?obszar=zly"),
        "praca:runbooki", ("praca:runbook", [1]), "praca:rozwoj",
        "praca:szukanie", "praca:cv", "praca:aplikacje", ("praca:aplikacje", [], "?status=etapy"),
        "praca:aplikacja_nowa", ("praca:aplikacja", [1]), ("praca:aplikacja", [2]), ("praca:aplikacja", [3]),
        ("praca:aplikacja", [4]),
        "praca:celowanie", ("praca:celowanie", [], "?koszty_zycia=5000&obecne_netto=6000&bufor=10&stanowisko=Cloud+Engineer%7Cmid&forma=B2B&narzut=10"),
        ("praca:celowanie", [], "?koszty_zycia=abc"),
    ]
    fragmenty = [
        ("praca:r2m", [], "?obszar=wsparcie"),
        ("praca:zgloszenie", [1]), ("praca:zgloszenie", [3]),
        ("praca:aplikacje", [], "?status=oferta"),
        ("praca:celowanie", [], "?koszty_zycia=5000&obecne_netto=6000&bufor=15&stanowisko=DevOps+Engineer%7Cmid&forma=zlecenie&narzut=5"),
        ("praca:formularz", ["zgloszenie"]), ("praca:formularz", ["runbook"]), ("praca:formularz", ["cv"]),
        ("praca:formularz", ["runbook"], "?obszar=siec"),
    ]
    posty = [
        (("praca:formularz", ["zgloszenie"]), {"obszar": "siec", "tytul": "VPN", "priorytet": "wysoki"}, ZAPIS),
        (("praca:formularz", ["zgloszenie"]), {"obszar": "xx", "tytul": "VPN", "priorytet": "wysoki"}, "Wybierz poprawną wartość"),
        (("praca:formularz", ["runbook"]), {"tytul": "T", "obszar": "siec", "incydent": "I", "kroki": "a\nb"}, ZAPIS),
        (("praca:formularz", ["runbook"]), {"tytul": "T", "obszar": "siec", "incydent": "I", "kroki": "a"}, "co najmniej 2 kroków"),
        (("praca:formularz", ["cv"]), {"nazwa": "X", "typ_stanowiska": "DevOps", "jezyk": "PL"}, "To pole jest wymagane"),
    ]

    def _apl(self, **kw):
        d = {"firma": "F", "stanowisko": "S", "data": f"{timezone.localdate():%Y-%m-%d}", "wersja_cv": "1",
             "ogloszenie_tresc": "treść", "umowa": "UoP"}
        d.update(kw)
        return d

    def test_aplikacja_post(self):
        url = reverse("praca:aplikacja_nowa")
        r = self.client.post(url, self._apl(), **HX)
        self.assertContains(r, ZAPIS)
        self.assertNotContains(r, "<html")
        r = self.client.post(url, self._apl(widelki_od="20000", widelki_do="10000"), **HX)
        self.assertContains(r, "Górna granica")
        jutro = timezone.localdate() + timedelta(days=1)
        r = self.client.post(url, self._apl(data=f"{jutro:%Y-%m-%d}"), **HX)
        self.assertContains(r, "w przyszłości")

    def test_cv_upload(self):
        url = reverse("praca:formularz", args=["cv"])
        dane = {"nazwa": "X", "typ_stanowiska": "DevOps", "jezyk": "PL"}
        r = self.client.post(url, {**dane, "plik": SimpleUploadedFile("cv.pdf", b"%PDF-1.4", "application/pdf")}, **HX)
        self.assertContains(r, ZAPIS)
        r = self.client.post(url, {**dane, "plik": SimpleUploadedFile("cv.docx", b"x")}, **HX)
        self.assertContains(r, "musi być w PDF")

    def test_kalkulator_liczy(self):
        url = reverse("praca:celowanie") + "?koszty_zycia=5000&obecne_netto=6000&bufor=15&stanowisko=DevOps+Engineer%7Cmid&forma=UoP&narzut=10"
        r = self.client.get(url, **HX)
        self.assertContains(r, "Ile podać w rekrutacji")
        self.assertContains(r, 'id="celowanie-wynik"')

    def test_kalkulator_blad(self):
        r = self.client.get(reverse("praca:celowanie") + "?koszty_zycia=-5", **HX)
        self.assertContains(r, "Popraw dane")

    def test_rekruter_maskowany(self):
        r = self.client.get(reverse("praca:aplikacja", args=[1]))
        self.assertNotContains(r, "Zielińska")

    def test_404(self):
        self.assertEqual(self.client.get(reverse("praca:aplikacja", args=[99])).status_code, 404)
        self.assertEqual(self.client.get(reverse("praca:formularz", args=["xx"])).status_code, 404)
        self.assertEqual(self.client.get(reverse("praca:zgloszenie", args=[99])).status_code, 404)
