"""Plan budowy: szuflada i strona tylko dla właściciela, zapis odhaczeń do pliku (bez bazy)."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from django.test import SimpleTestCase, override_settings
from django.urls import reverse

from tests.pomocnicze import HX, JakoWlascicielMixin, ustaw_role
from wspolne import postep
from wspolne.nav import MODULY


TRZY = ["etap0.docker", "etap0.compose", "etap0.zmienne"]


class PlanBudowyTest(JakoWlascicielMixin, SimpleTestCase):
    def setUp(self):
        super().setUp()
        katalog = self.enterContext(tempfile.TemporaryDirectory())
        self.plik = Path(katalog) / "postep.json"
        self.enterContext(override_settings(NF_POSTEP_PLIK=self.plik))

    def test_kolejnosc_jak_heksy(self):
        grupy = postep.plan(set())["grupy"]
        self.assertEqual([g.id for g in grupy[:2]], ["etap0", "wspolne"])
        self.assertEqual([g.id for g in grupy[2:2 + len(MODULY)]], [m.app for m in MODULY])
        self.assertEqual([g.numer for g in grupy[2:2 + len(MODULY)]], list(range(1, len(MODULY) + 1)))
        self.assertEqual([g.id for g in grupy[-3:]], ["etap2", "etap3", "etap4"])

    def test_kroki_z_kontraktu_modulu(self):
        """Każda funkcja kontraktu, struktura i formularz to krok; pomocnicze i bazowe pominięte."""
        ids = postep.wszystkie_id()
        for oczekiwany in ("kalendarz.f.get_week_events", "kalendarz.f.get_public_busy", "kalendarz.s.Wydarzenie",
                           "kalendarz.form.ZaproszenieForm", "kalendarz.form.KilkugodzinneForm",
                           "magazyn.f.get_items", "prezenty.testy_wycieku", "etap0.axes"):
            self.assertIn(oczekiwany, ids)
        for pominiety in ("kalendarz.f.poczatek_tygodnia", "kalendarz.f.przesun", "kalendarz.form.WspolnyFormularz",
                          "finanse.f.miesiac_nazwa", "magazyn.form.LokalizacjaPola"):
            self.assertNotIn(pominiety, ids)
        self.assertEqual(len(ids), sum(len(g.kroki) for g in postep.plan(set())["grupy"]))  # id są unikalne
        for g in postep.plan(set())["grupy"]:
            for k in g.kroki:
                self.assertTrue(k.nazwa.strip(), k.id)

    def test_strona_i_fragment(self):
        r = self.client.get(reverse("wspolne:plan_budowy"))
        self.assertContains(r, "<h1>Plan budowy</h1>", html=False)
        self.assertContains(r, 'name="zrobione"', count=len(postep.wszystkie_id()))
        self.assertNotContains(r, 'id="szuflada-planu"')  # na własnej stronie bez szuflady
        self.assertContains(r, "Teraz: <strong>Etap 0 · fundament</strong>", html=False)
        r = self.client.get(reverse("wspolne:plan_budowy"), **HX)
        self.assertNotContains(r, "<html")
        self.assertContains(r, 'id="plan-budowy"')

    def test_szuflada_tylko_u_wlasciciela(self):
        self.assertContains(self.client.get("/magazyn/"), 'id="szuflada-planu"')
        ustaw_role(self.client, "gosc", 1)
        self.assertNotContains(self.client.get("/kalendarz/"), "szuflada-planu")
        self.assertEqual(self.client.get(reverse("wspolne:plan_budowy")).status_code, 403)
        ustaw_role(self.client, "anonim")
        self.assertEqual(self.client.post(reverse("wspolne:plan_budowy_zapisz"), {"zrobione": ["etap0.docker"]}).status_code, 302)
        self.assertFalse(self.plik.exists())

    def test_zapis_htmx_i_nieznane_id(self):
        r = self.client.post(reverse("wspolne:plan_budowy_zapisz"),
                             {"zrobione": [*TRZY, "kalendarz.migracje", "zly.id"]}, **HX)
        self.assertContains(r, 'id="plan-podsumowanie"')
        self.assertContains(r, 'id="plan-licznik-etap0" class="plan-licznik" hx-swap-oob="true">3/18', html=False)
        self.assertContains(r, "Teraz: <strong>Etap 0 · fundament</strong>", html=False)
        zapisane = json.loads(self.plik.read_text(encoding="utf-8"))["zrobione"]
        self.assertEqual(zapisane, sorted([*TRZY, "kalendarz.migracje"]))
        strona = self.client.get(reverse("wspolne:plan_budowy")).content.decode()
        self.assertIn('value="kalendarz.migracje" checked', strona)
        self.assertNotIn('value="kalendarz.services" checked', strona)

    def test_ukonczona_grupa_i_nastepna(self):
        etap0 = [k.id for k in postep.plan(set())["grupy"][0].kroki]
        r = self.client.post(reverse("wspolne:plan_budowy_zapisz"), {"zrobione": etap0}, **HX)
        self.assertContains(r, f'plan-licznik--gotowe" hx-swap-oob="true">{len(etap0)}/{len(etap0)}', html=False)
        self.assertContains(r, "Teraz: <strong>Wspólne (start, przypomnienia, kontakty)</strong>", html=False)

    def test_odznaczenie_wszystkiego_i_bez_js(self):
        self.client.post(reverse("wspolne:plan_budowy_zapisz"), {"zrobione": ["etap0.docker"]}, **HX)
        r = self.client.post(reverse("wspolne:plan_budowy_zapisz"), {})
        self.assertRedirects(r, reverse("wspolne:plan_budowy"), fetch_redirect_response=False)
        self.assertEqual(json.loads(self.plik.read_text(encoding="utf-8"))["zrobione"], [])
        self.assertEqual(self.client.get(reverse("wspolne:plan_budowy_zapisz")).status_code, 405)

    def test_uszkodzony_plik(self):
        self.plik.write_text("{nie json", encoding="utf-8")
        self.assertEqual(self.client.get(reverse("wspolne:plan_budowy")).status_code, 200)
        self.assertEqual(postep.wczytaj(), set())
