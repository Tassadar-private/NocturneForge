from django.test import SimpleTestCase

from tests.pomocnicze import JakoWlascicielMixin, StronyMixin


class WspolneStronyTest(StronyMixin, SimpleTestCase):
    strony = [
        "wspolne:index",
        "wspolne:agenci",
        "wspolne:lokalizacje",
    ]
    fragmenty = [
        ("wspolne:agenci", [], "?status=planowany"),
        "wspolne:agenci_lista",
        ("wspolne:agent", ["kalendarz"]),
        ("wspolne:agent", ["przepisy"]),
        "wspolne:lokalizacje",
    ]

    def test_start_ma_wszystkie_moduly(self):
        from wspolne.nav import MODULY
        from django.urls import reverse

        r = self.client.get(reverse("wspolne:index"))
        for m in MODULY:
            self.assertContains(r, reverse(f"{m.app}:index"))

    def test_csrf_w_hx_headers(self):
        from django.urls import reverse

        r = self.client.get(reverse("wspolne:index"))
        self.assertContains(r, "hx-headers='{\"X-CSRFToken\"")
        self.assertContains(r, "htmx-2.min.js")

    def test_nieznany_agent_404(self):
        from django.urls import reverse

        r = self.client.get(reverse("wspolne:agent", args=["nie-ma"]))
        self.assertEqual(r.status_code, 404)


class StartTest(JakoWlascicielMixin, SimpleTestCase):
    def test_dwanascie_najblizszych_przypomnien_po_kolei(self):
        from wspolne import mock
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Wybierz moduł")
        przyp = r.context["przypomnienia"]
        self.assertEqual(len(przyp), 12)
        wszystkie = mock.get_upcoming_reminders(limit=99)
        self.assertGreater(len(wszystkie), 12)
        self.assertEqual([p.id for p in przyp], [p.id for p in wszystkie][:12])
        for p in przyp:
            self.assertContains(r, f'class="przyp--{p.modul}"')
        self.assertEqual([p.kiedy for p in przyp], sorted(p.kiedy for p in przyp))
        self.assertNotContains(r, "uźni")


class BezPaskaTest(JakoWlascicielMixin, SimpleTestCase):
    def test_brak_bocznego_menu_i_przycisk_start_w_kazdym_module(self):
        from django.urls import reverse
        from wspolne.nav import MODULY

        for m in MODULY:
            r = self.client.get(reverse(f"{m.app}:index"))
            self.assertNotContains(r, 'id="nav-glowna"')
            self.assertContains(r, 'class="wroc-start"', msg_prefix=m.app)
        start = self.client.get("/")
        self.assertNotContains(start, 'class="wroc-start"')
        self.assertContains(start, 'class="heks"', count=len(MODULY))  # „Stan agentów” to szuflada, nie heks


class LogowanieTest(JakoWlascicielMixin, SimpleTestCase):
    HX = {"HTTP_HX_REQUEST": "true"}

    def test_szuflada_na_kazdej_stronie_poza_logowaniem(self):
        for url in ("/", "/kalendarz/", "/magazyn/"):
            r = self.client.get(url)
            self.assertContains(r, 'id="szuflada-logowania"')
            self.assertContains(r, 'aria-controls="szuflada-logowania"')
            self.assertContains(r, 'autocomplete="current-password"')
        r = self.client.get("/logowanie/")
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, 'id="szuflada-logowania"')
        self.assertContains(r, 'id="logowanie-form"', count=1)

    def test_fragment_htmx_bez_html(self):
        r = self.client.get("/logowanie/", **self.HX)
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, "<html")
        self.assertContains(r, 'id="logowanie-fw"')

    def test_zle_dane_nie_loguja_i_nie_zwracaja_hasla(self):
        r = self.client.post("/logowanie/", {"login": " marek ", "haslo": "Tajne-Haslo-123"}, **self.HX)
        self.assertContains(r, "Nieprawidłowy login lub hasło.")
        self.assertNotContains(r, "Tajne-Haslo-123")
        self.assertNotContains(r, "<html")
        self.assertNotIn("HX-Redirect", r)

    def test_bledy_walidacji_bez_hasla_w_odpowiedzi(self):
        r = self.client.post("/logowanie/", {"login": "", "haslo": "Tajne-Haslo-123"}, **self.HX)
        self.assertContains(r, "Formularz zawiera błędy")
        self.assertNotContains(r, "Tajne-Haslo-123")
        r = self.client.post("/logowanie/", {"login": "marek", "haslo": ""}, **self.HX)
        self.assertContains(r, "Formularz zawiera błędy")

    def test_bez_htmx_pelna_strona(self):
        r = self.client.post("/logowanie/", {"login": "marek", "haslo": "x"})
        self.assertContains(r, "<html")
        self.assertContains(r, "Nieprawidłowy login lub hasło.")


class DolneAkcjeTest(JakoWlascicielMixin, SimpleTestCase):
    """„Start” stoi w lewym dolnym rogu, nad uchwytem szuflady „Stan agentów”."""

    def test_start_nad_uchwytem_agentow(self):
        html = self.client.get("/magazyn/").content.decode()
        stos = html.split('<nav class="dolne-akcje"', 1)[1].split("</nav>", 1)[0]
        self.assertIn('class="wroc-start"', stos)
        self.assertIn('class="uchwyt-agentow"', stos)
        self.assertLess(stos.index('class="wroc-start"'), stos.index('class="uchwyt-agentow"'))
        main = html.split('<main id="tresc"', 1)[1]
        self.assertNotIn('class="wroc-start"', main)

    def test_bez_agentow_sam_start(self):
        from tests.pomocnicze import ustaw_role

        ustaw_role(self.client, "anonim")
        html = self.client.get("/kalendarz/sprawdz/").content.decode()
        stos = html.split('<nav class="dolne-akcje"', 1)[1].split("</nav>", 1)[0]
        self.assertIn('class="wroc-start"', stos)
        self.assertNotIn("uchwyt-agentow", stos)


class SzablonyTest(SimpleTestCase):
    def test_brak_wielolinijkowych_komentarzy(self):
        """{# … #} w Django działa tylko w jednej linii — dłuższy trafiłby na stronę jako tekst."""
        import re
        from pathlib import Path

        from django.conf import settings

        zle = [str(p) for p in (Path(settings.BASE_DIR) / "templates").rglob("*.html")
               if re.search(r"\{#(?:(?!#\}).)*\n", p.read_text(encoding="utf-8"))]
        self.assertEqual(zle, [])
