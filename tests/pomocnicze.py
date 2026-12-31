"""Wspólna baza testów stron. Działa bez bazy i z bazą (settings.NF_BAZA).

Uruchamianie z katalogu głównego (PowerShell):
    $env:PYTHONPATH="web;."; $env:DJANGO_SETTINGS_MODULE="config.settings"; $env:DJANGO_DEBUG="1"
    .venv\\Scripts\\python.exe -m django test tests
"""

from __future__ import annotations


from django.test import SimpleTestCase, override_settings  # noqa: F401  (podklasy łączą mixiny z SimpleTestCase)
from django.urls import reverse

HX = {"HTTP_HX_REQUEST": "true"}

# Testy stron sprawdzają tryb bez bazy (przykładowe osoby z mock.py) także wtedy, gdy baza jest
# skonfigurowana. Prawdziwe konta testuje tests/wspolne/test_konta_baza.py.
BEZ_BAZY = {
    "NF_BAZA": False,
    "NF_PODGLAD_TYLKO_WLASCICIEL": False,
    "SESSION_ENGINE": "django.contrib.sessions.backends.signed_cookies",
}


def adres(spec) -> str:
    """spec: "app:nazwa" | ("app:nazwa", [args]) | ("app:nazwa", [args], "?query")."""
    if isinstance(spec, str):
        return reverse(spec)
    nazwa, args, *reszta = spec
    return reverse(nazwa, args=args) + (reszta[0] if reszta else "")


def ustaw_role(client, rola: str, osoba: int | None = None) -> None:
    """Rola w podglądzie (ciasteczka nf_rola / nf_osoba). Działa tylko przy NF_PODGLAD_ROLI=True."""
    client.cookies["nf_rola"] = rola
    if osoba is None:
        client.cookies.pop("nf_osoba", None)
    else:
        client.cookies["nf_osoba"] = str(osoba)


class JakoWlascicielMixin:
    """Testy działają jako właściciel: NF_PODGLAD_ROLI=True + ciasteczko nf_rola=wlasciciel.
    Nie zależy od DEBUG — tryb podglądu włącza override_settings."""

    rola_testu = "wlasciciel"

    def setUp(self):
        super().setUp()
        self.enterContext(override_settings(NF_PODGLAD_ROLI=True, **BEZ_BAZY))
        ustaw_role(self.client, self.rola_testu)


class StronyMixin(JakoWlascicielMixin):
    """Podklasa ustawia listy:
    strony     – adresy pełnych stron: 200 i <html
    fragmenty  – adresy endpointów HTMX: 200 i brak <html przy nagłówku HX-Request
    posty      – (adres, dane, oczekiwany_tekst): POST z HX-Request, 200, fragment, tekst w odpowiedzi
    """

    strony: list = []
    fragmenty: list = []
    posty: list = []

    def test_strony_zwracaja_200(self):
        for spec in self.strony:
            url = adres(spec)
            with self.subTest(url=url):
                r = self.client.get(url)
                self.assertEqual(r.status_code, 200, url)
                self.assertContains(r, "<html", msg_prefix=url)

    def test_fragmenty_htmx_bez_html(self):
        for spec in self.fragmenty:
            url = adres(spec)
            with self.subTest(url=url):
                r = self.client.get(url, **HX)
                self.assertEqual(r.status_code, 200, url)
                self.assertNotContains(r, "<html", msg_prefix=url)

    def test_fragmenty_bez_htmx_jako_strona(self):
        for spec in self.fragmenty:
            url = adres(spec)
            with self.subTest(url=url):
                r = self.client.get(url)
                self.assertEqual(r.status_code, 200, url)

    def test_posty_zwracaja_fragment(self):
        for spec, dane, tekst in self.posty:
            url = adres(spec)
            with self.subTest(url=url):
                r = self.client.post(url, dane, **HX)
                self.assertEqual(r.status_code, 200, url)
                self.assertNotContains(r, "<html", msg_prefix=url)
                self.assertContains(r, tekst, msg_prefix=url)
