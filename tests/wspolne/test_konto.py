"""Lokalne konto właściciela: logowanie do podpisanej sesji, wylogowanie, brak wycieku hasła.
Testy używają własnego pliku konta w katalogu tymczasowym (nie czytają lokalne/)."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from django.contrib.auth.hashers import make_password
from django.test import SimpleTestCase, override_settings
from django.urls import reverse

from tests.pomocnicze import BEZ_BAZY, HX

HASLO = "Testowe-Haslo-42"
SZYBKI_HASH = ["django.contrib.auth.hashers.MD5PasswordHasher"]


@override_settings(PASSWORD_HASHERS=SZYBKI_HASH, NF_PODGLAD_ROLI=False, **BEZ_BAZY)
class KontoWlascicielaTest(SimpleTestCase):
    def setUp(self):
        super().setUp()
        katalog = self.enterContext(tempfile.TemporaryDirectory())
        plik = Path(katalog) / "konto.json"
        with override_settings(PASSWORD_HASHERS=SZYBKI_HASH):
            plik.write_text(json.dumps({"login": "Owner", "rola": "wlasciciel", "haslo_hash": make_password(HASLO)}),
                            encoding="utf-8")
        self.enterContext(override_settings(NF_KONTO_PLIK=plik))

    def _zaloguj(self, **dodatkowe):
        return self.client.post(reverse("wspolne:logowanie"), {"login": "Owner", "haslo": HASLO, **dodatkowe}, **HX)

    def test_logowanie_daje_dostep_do_wszystkiego(self):
        self.assertEqual(self.client.get(reverse("finanse:index")).status_code, 302)
        r = self._zaloguj()
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["HX-Redirect"], "/")
        self.assertNotContains(r, HASLO)
        for url in (reverse("finanse:index"), reverse("wspolne:dostepy"), reverse("wspolne:agenci"), reverse("prezenty:linki")):
            self.assertEqual(self.client.get(url).status_code, 200, url)
        start = self.client.get(reverse("wspolne:index"))
        self.assertContains(start, "przyp-lista")
        self.assertContains(start, "Zalogowano jako <strong>Owner</strong>")
        self.assertContains(start, 'id="szuflada-agentow"')

    def test_powrot_na_next_i_odrzucenie_obcego_adresu(self):
        self.assertEqual(self._zaloguj(next="/magazyn/")["HX-Redirect"], "/magazyn/")
        self.client.post(reverse("wspolne:wylogowanie"))
        self.assertEqual(self._zaloguj(next="https://zly.example/")["HX-Redirect"], "/")

    def test_bledne_haslo_i_login(self):
        for login, haslo in (("Owner", "zle"), ("owner", HASLO), ("Inny", HASLO)):
            r = self.client.post(reverse("wspolne:logowanie"), {"login": login, "haslo": haslo}, **HX)
            with self.subTest(login=login):
                self.assertContains(r, "Nieprawidłowy login lub hasło.")
                self.assertNotIn("HX-Redirect", r)
                self.assertNotContains(r, haslo)
        self.assertEqual(self.client.get(reverse("finanse:index")).status_code, 302)

    def test_wylogowanie(self):
        self._zaloguj()
        r = self.client.post(reverse("wspolne:wylogowanie"))
        self.assertRedirects(r, "/", fetch_redirect_response=False)
        self.assertEqual(self.client.get(reverse("finanse:index")).status_code, 302)
        self.assertEqual(self.client.get(reverse("wspolne:wylogowanie")).status_code, 405)

    def test_zapamietaj_ustawia_dluga_sesje(self):
        self._zaloguj(zapamietaj="on")
        self.assertEqual(self.client.session.get_expiry_age(), 60 * 60 * 24 * 30)
        self.client.post(reverse("wspolne:wylogowanie"))
        self._zaloguj()
        self.assertTrue(self.client.session.get_expire_at_browser_close())

    def test_brak_pliku_konta_nikogo_nie_loguje(self):
        with override_settings(NF_KONTO_PLIK=Path("nie_ma_takiego_pliku.json")):
            self.assertContains(self._zaloguj(), "Nieprawidłowy login lub hasło.")
