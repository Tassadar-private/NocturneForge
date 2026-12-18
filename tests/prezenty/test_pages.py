import time
from unittest import mock as umock

from django.test import SimpleTestCase
from django.urls import reverse

from prezenty import mock, tokeny
from tests.pomocnicze import HX, JakoWlascicielMixin, StronyMixin, ustaw_role

ZAPIS = "Zapis niezaimplementowany (backend)"
NICK = "Ciocia Ala"  # nick z mock._rezerwacje() — nie może trafić do żadnego widoku


def token(link_id: int) -> str:
    return tokeny.utworz_token(mock.get_guest_link(link_id))


class PrezentyStronyTest(StronyMixin, SimpleTestCase):
    """Właściciel: strony, fragmenty HTMX, POST-y."""

    strony = [
        "prezenty:index",
        ("prezenty:index", [], "?status=ukryta"),
        "prezenty:zrodla",
        "prezenty:preferencje",
        "prezenty:linki",
        # widoki gościa w podglądzie właściciela
        ("prezenty:pozycja", [1]),
        "prezenty:nie_wiem",
        ("prezenty:nie_wiem", [], "?budzet=200"),
        "prezenty:mam",
        "prezenty:pomysly",
    ]
    fragmenty = [
        ("prezenty:index", [], "?status=otrzymana"),
        "prezenty:dodaj",
        ("prezenty:edytuj", [1]),
        ("prezenty:status", [1]),
        ("prezenty:otrzymalem", [1]),
        "prezenty:link_dodaj",
        ("prezenty:link_uniewaznij", [1]),
        ("prezenty:nie_wiem", [], "?budzet=300"),
    ]
    posty = [
        ("prezenty:dodaj", {"nazwa": "Lampka", "kategoria": "Inne", "priorytet": "2", "cena_od": "50",
                            "cena_do": "100"}, ZAPIS),
        ("prezenty:dodaj", {"nazwa": "Lampka", "kategoria": "Inne", "priorytet": "2", "cena_od": "100",
                            "cena_do": "50"}, "nie może być niższa"),
        (("prezenty:edytuj", [1]), {"nazwa": "Młynek", "kategoria": "Kuchnia", "priorytet": "1",
                                    "link": "https://example.com/m"}, ZAPIS),
        (("prezenty:status", [1]), {"status": "ukryta"}, ZAPIS),
        (("prezenty:status", [1]), {"status": "zla"}, "Wybierz poprawną wartość"),
        (("prezenty:otrzymalem", [1]), {"dokad": "magazyn", "przypomnij": "on"}, "przypomnienie o podziękowaniu"),
        ("prezenty:zrodla", {"elektronika": "on", "kategorie_magazynu": ["Narzędzia"]}, ZAPIS),
        ("prezenty:preferencje", {"rozmiary": "buty: 44\nkoszulka: L", "ulubione_kolory": "zielony"}, ZAPIS),
        ("prezenty:preferencje", {"rozmiary": "buty 44"}, "co: rozmiar"),
        ("prezenty:link_dodaj", {"etykieta": "Rodzina", "waznosc_dni": "14"}, "/prezenty/g/"),
        ("prezenty:link_dodaj", {"etykieta": "Rodzina", "waznosc_dni": "0"}, "większa lub równa 1"),
        (("prezenty:link_uniewaznij", [1]), {"potwierdz": "on"}, ZAPIS),
    ]

    def test_wlasciciel_nie_widzi_rezerwacji(self):
        adresy = [adres for adres in (
            reverse("prezenty:index"), reverse("prezenty:index") + "?status=aktywna",
            reverse("prezenty:zrodla"), reverse("prezenty:linki"),
            reverse("prezenty:pozycja", args=[3]),  # pozycja zarezerwowana w mocku
            reverse("prezenty:pozycja", args=[mock.ID_ELEKTRONIKA + 3]),
            reverse("prezenty:nie_wiem") + "?budzet=1000",
            reverse("prezenty:mam"), reverse("prezenty:pomysly"),
            reverse("prezenty:g_index", args=[token(1)]),  # właściciel na linku z tokenem
        )]
        for url in adresy:
            with self.subTest(url=url):
                r = self.client.get(url)
                self.assertEqual(r.status_code, 200)
                self.assertNotContains(r, "zarezerwowane")
                self.assertNotContains(r, NICK)
                self.assertNotContains(r, "Kupuję to")

    def test_wlasciciel_nie_rezerwuje(self):
        for url in (reverse("prezenty:kupuje", args=[3]), reverse("prezenty:cofnij", args=[1])):
            with self.subTest(url=url):
                r = self.client.get(url, **HX)
                self.assertEqual(r.status_code, 200)
                self.assertContains(r, "nie widzisz, co jest zajęte")
                self.assertNotContains(r, "Ktoś już to kupuje")
                self.assertNotContains(r, NICK)
                self.assertEqual(self.client.post(url, {"potwierdz": "on"}, **HX).status_code, 403)

    def test_mock_wlasciciela_bez_rezerwacji(self):
        p = mock.get_gift_ideas_owner()[0]
        self.assertFalse(hasattr(p, "zarezerwowany"))
        self.assertFalse(any("rezerw" in nazwa for nazwa in vars(p)))

    def test_lista_ma_statusy_i_zrodla_automatyczne(self):
        r = self.client.get(reverse("prezenty:index"))
        for tekst in ("aktywna", "ukryta", "otrzymana", "Multimetr", "Monitor 27"):
            self.assertContains(r, tekst)
        self.assertNotContains(r, "Dysk NVMe")  # bez flagi moze_byc_prezentem

    def test_linki_do_sklepow_bez_referera(self):
        r = self.client.get(reverse("prezenty:index"))
        self.assertContains(r, 'href="https://example.com/mlynek" rel="noopener noreferrer" target="_blank"')


class PrezentyGoscTest(JakoWlascicielMixin, SimpleTestCase):
    """Gość zalogowany (rola z podglądu), bez tokenu."""

    def setUp(self):
        super().setUp()
        ustaw_role(self.client, "gosc", 1)

    def test_gosc_widzi_liste_i_stan_rezerwacji(self):
        r = self.client.get(reverse("prezenty:index"))
        self.assertEqual(r.status_code, 200)
        self.assertTemplateUsed(r, "prezenty/gosc/lista.html")
        self.assertContains(r, "Zestaw do kaligrafii")
        self.assertContains(r, "zarezerwowane")
        self.assertContains(r, "Kupuję to")
        self.assertContains(r, "Rozmiary i preferencje")
        self.assertContains(r, "Najbliższa okazja")
        self.assertNotContains(r, NICK)
        self.assertNotContains(r, "Kubek termiczny")  # ukryta
        self.assertNotContains(r, "Plecak miejski")  # otrzymana
        self.assertNotContains(r, reverse("prezenty:dodaj"))

    def test_filtr_htmx(self):
        r = self.client.get(reverse("prezenty:index") + "?kategoria=Kuchnia&budzet=200", **HX)
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, "<html")
        self.assertContains(r, "Młynek")
        self.assertNotContains(r, "Bluza")

    def test_strony_goscia(self):
        for url in (reverse("prezenty:pozycja", args=[1]), reverse("prezenty:nie_wiem"),
                    reverse("prezenty:nie_wiem") + "?budzet=200", reverse("prezenty:mam"),
                    reverse("prezenty:pomysly"), reverse("prezenty:kupuje", args=[1])):
            with self.subTest(url=url):
                r = self.client.get(url)
                self.assertEqual(r.status_code, 200)
                self.assertNotContains(r, NICK)

    def test_nie_wiem_proponuje_wolne_w_budzecie(self):
        r = self.client.get(reverse("prezenty:nie_wiem") + "?budzet=200", **HX)
        self.assertContains(r, "Młynek")
        self.assertNotContains(r, "Zestaw do kaligrafii")  # zarezerwowany
        self.assertNotContains(r, "Monitor")  # poza budżetem
        self.assertEqual(len(mock.zaproponuj(None)), 3)

    def test_mam_bez_lokalizacji_i_ilosci(self):
        r = self.client.get(reverse("prezenty:mam"))
        self.assertContains(r, "Wiertarka udarowa")
        self.assertNotContains(r, "Makaron")  # kategoria Spożywcze niewybrana
        self.assertNotContains(r, "szt.")
        self.assertNotContains(r, "Cyberpunk")  # status „chce” to lista życzeń, nie „mam”

    def test_zarzadzanie_dla_goscia_403(self):
        for nazwa, args in (("dodaj", []), ("edytuj", [1]), ("status", [1]), ("otrzymalem", [1]),
                            ("zrodla", []), ("preferencje", []), ("linki", []), ("link_dodaj", []),
                            ("link_uniewaznij", [1])):
            with self.subTest(nazwa=nazwa):
                self.assertEqual(self.client.get(reverse(f"prezenty:{nazwa}", args=args)).status_code, 403)

    def test_kupuje_ustawia_ciasteczko_i_cofnij(self):
        cofnij_bez = self.client.post(reverse("prezenty:cofnij", args=[2]), {"potwierdz": "on"}, **HX)
        self.assertEqual(cofnij_bez.status_code, 403)
        r = self.client.post(reverse("prezenty:kupuje", args=[1]), {"nick": "Tajny", "potwierdz": "on"}, **HX)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, ZAPIS)
        self.assertIn("nf_prezenty_rez", r.cookies)
        rez_id = mock.zarezerwuj(1).id
        lista = self.client.get(reverse("prezenty:index"))
        self.assertContains(lista, "zarezerwowane przez Ciebie")
        self.assertContains(lista, reverse("prezenty:cofnij", args=[rez_id]))
        self.assertNotContains(lista, "Tajny")
        r = self.client.post(reverse("prezenty:cofnij", args=[rez_id]), {"potwierdz": "on"}, **HX)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Rezerwacja cofnięta")

    def test_cofnij_z_podrobionym_ciasteczkiem_403(self):
        self.client.cookies["nf_prezenty_rez"] = "1:3"
        self.assertEqual(self.client.post(reverse("prezenty:cofnij", args=[1]), {"potwierdz": "on"}).status_code, 403)

    def test_cofnij_get_bez_ciasteczka_404(self):
        self.assertEqual(self.client.get(reverse("prezenty:cofnij", args=[1])).status_code, 404)

    def test_kupuje_zarezerwowane(self):
        r = self.client.get(reverse("prezenty:kupuje", args=[3]), **HX)
        self.assertContains(r, "Ktoś już to kupuje")
        self.assertNotContains(r, NICK)


class PrezentyTokenTest(JakoWlascicielMixin, SimpleTestCase):
    """Linki z tokenem: anonim, bez ciasteczek roli."""

    def setUp(self):
        super().setUp()
        ustaw_role(self.client, "anonim")
        self.t = token(1)

    def test_wazny_token_strony(self):
        for url in (reverse("prezenty:g_index", args=[self.t]),
                    reverse("prezenty:g_pozycja", args=[self.t, 1]),
                    reverse("prezenty:g_nie_wiem", args=[self.t]),
                    reverse("prezenty:g_nie_wiem", args=[self.t]) + "?budzet=200",
                    reverse("prezenty:g_mam", args=[self.t]),
                    reverse("prezenty:g_pomysly", args=[self.t]),
                    reverse("prezenty:g_kupuje", args=[self.t, 1])):
            with self.subTest(url=url):
                r = self.client.get(url)
                self.assertEqual(r.status_code, 200)
                self.assertEqual(r["Referrer-Policy"], "no-referrer")
                self.assertNotContains(r, NICK)

    def test_strona_tokenu_to_widok_goscia(self):
        r = self.client.get(reverse("prezenty:g_index", args=[self.t]))
        self.assertTemplateUsed(r, "prezenty/gosc/lista.html")
        self.assertContains(r, "zarezerwowane")
        # linki wewnątrz zachowują token
        self.assertContains(r, reverse("prezenty:g_kupuje", args=[self.t, 1]))
        self.assertContains(r, reverse("prezenty:g_nie_wiem", args=[self.t]))
        # bez kontrolek właściciela
        for zakazane in (reverse("prezenty:dodaj"), reverse("prezenty:linki"), reverse("prezenty:zrodla"), "Edytuj"):
            self.assertNotContains(r, zakazane)

    def test_token_nie_daje_dostepu_poza_prezentami(self):
        self.client.get(reverse("prezenty:g_index", args=[self.t]))
        self.assertEqual(self.client.get(reverse("prezenty:index")).status_code, 302)
        self.assertEqual(self.client.get(reverse("kalendarz:index")).status_code, 302)

    def test_rezerwacja_przez_token(self):
        r = self.client.post(reverse("prezenty:g_kupuje", args=[self.t, 1]), {"potwierdz": "on"}, **HX)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Referrer-Policy"], "no-referrer")
        rez_id = mock.zarezerwuj(1).id
        r = self.client.post(reverse("prezenty:g_cofnij", args=[self.t, rez_id]), {"potwierdz": "on"}, **HX)
        self.assertEqual(r.status_code, 200)

    def test_cofnij_bez_ciasteczka_403(self):
        r = self.client.post(reverse("prezenty:g_cofnij", args=[self.t, 1]), {"potwierdz": "on"})
        self.assertEqual(r.status_code, 403)

    def _niewazny(self, t):
        r = self.client.get(reverse("prezenty:g_index", args=[t]))
        self.assertEqual(r.status_code, 403)
        self.assertContains(r, "Link wygasł", status_code=403)
        self.assertEqual(r["Referrer-Policy"], "no-referrer")
        self.assertNotContains(r, "Młynek", status_code=403)

    def test_wygasly_token(self):
        link = mock.get_guest_link(2)  # ważny 7 dni
        with umock.patch("time.time", return_value=time.time() - 8 * 24 * 3600):
            stary = tokeny.utworz_token(link)
        self._niewazny(stary)

    def test_zmieniony_token(self):
        self._niewazny(self.t[:-1] + ("A" if self.t[-1] != "A" else "B"))
        self._niewazny("2" + self.t[1:])  # podmienione id linku
        self._niewazny("smieci")

    def test_uniewazniony_token(self):
        self.assertIn(3, mock.get_revoked_links())
        self._niewazny(token(3))

    def test_nieistniejacy_link(self):
        self._niewazny(tokeny.utworz_token(mock.LinkDlaGosci(999, "x", mock._dzis(), 30)))

    def test_niewazny_token_na_podstronach(self):
        for url in (reverse("prezenty:g_pozycja", args=["zly", 1]), reverse("prezenty:g_mam", args=["zly"]),
                    reverse("prezenty:g_kupuje", args=["zly", 1])):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)

    def test_linki_do_sklepow_noopener(self):
        r = self.client.get(reverse("prezenty:g_pozycja", args=[self.t, 1]))
        self.assertContains(r, 'rel="noopener noreferrer" target="_blank"')

    def test_sprawdz_token(self):
        self.assertEqual(tokeny.sprawdz_token(self.t).id, 1)
        self.assertIsNone(tokeny.sprawdz_token(""))


class ElektronikaPrezentTest(StronyMixin, SimpleTestCase):
    def test_etykieta_i_checkbox(self):
        self.assertContains(self.client.get(reverse("elektronika:do_kupienia")), "może być prezentem")
        self.assertContains(self.client.get(reverse("elektronika:wishlist_dodaj")), 'name="moze_byc_prezentem"')
