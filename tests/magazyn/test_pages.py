from django.test import SimpleTestCase
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from tests.pomocnicze import HX, StronyMixin


def _jutro(dni=1):
    return f"{timezone.localdate() + timedelta(days=dni):%Y-%m-%d}"


class MagazynStronyTest(StronyMixin, SimpleTestCase):
    strony = [
        "magazyn:index",
        "magazyn:dodaj",
        ("magazyn:szkice", ["mail"]),
        ("magazyn:szkice", ["link"]),
        ("magazyn:szkice", ["paragon"]),
        "magazyn:czy_jest",
        ("magazyn:czy_jest", [], "?nazwa=makaron&ilosc=2&cena=5.99"),
        "magazyn:nowy",
        ("magazyn:nowy", [], "?nazwa=Filtry&ilosc=1"),
        ("magazyn:partia", [1]),
        ("magazyn:partia", [2], "?ilosc=4&cena=4.29"),
        "magazyn:lista_zakupow",
        "magazyn:usun_wybor",
        ("magazyn:usun_wybor", [], "?q=mleko"),
        ("magazyn:usun", [1]),  # kilka partii
        ("magazyn:usun", [3]),  # jedna partia
        ("magazyn:usun", [10]),  # ilość 0
        "magazyn:wypozyczenia",
        "magazyn:wypozyczenie_nowe",
        ("magazyn:wypozyczenie_nowe", [], "?kierunek=ode_mnie&przedmiot=5"),
        ("magazyn:wypozyczenie_nowe", [], "?kierunek=od_kogos"),
        "magazyn:zwrot_wybor",
        ("magazyn:zwrot", [1]),
        "magazyn:szukaj",
        ("magazyn:szukaj", [], "?sposob=nazwa&q=makron"),
        ("magazyn:szukaj", [], "?sposob=skan&kod=QR-SP-1"),
        ("magazyn:szukaj", [], "?sposob=filtr&kategoria=Spożywcze"),
        ("magazyn:karta", [1]),
        ("magazyn:karta", [4]),
        "magazyn:gwarancje",
        "magazyn:gwarancja_dodaj",
        "magazyn:reklamacja_nowa",
        "magazyn:reklamacje",
        "magazyn:archiwum",
    ]
    fragmenty = [
        ("magazyn:czy_jest", [], "?nazwa=mleko"),
        ("magazyn:usun_wybor", [], "?kod=QR-WIERT"),
        ("magazyn:zwrot_wybor", [], "?kod=QR-WIERT"),
        ("magazyn:przedluz", [1]),
        ("magazyn:szukaj", [], "?sposob=nazwa&q=xyzzy"),  # 0 wyników
        ("magazyn:szukaj", [], "?sposob=nazwa&q=telefon"),  # 0 → było kiedyś
        ("magazyn:szukaj", [], "?sposob=nazwa&q=wiertarka"),  # 1 → karta
        ("magazyn:szukaj", [], "?sposob=filtr&tag=kombucza"),  # wiele
        ("magazyn:podpowiedzi", [], "?q=mak"),
        ("magazyn:przenies", [1]),
        ("magazyn:przenies", [1], "?tryb=popraw"),
        ("magazyn:reklamacja_status", [1]),
        ("magazyn:dodaj_do_listy", [10]),
    ]

    @property
    def posty(self):
        return [
            (("magazyn:szkice", ["link"]), {"url": "https://sklep.example/p/1"}, "Szkice do zatwierdzenia"),
            (("magazyn:szkice", ["link"]), {"url": "to-nie-link"}, "Wpisz poprawny URL"),
            (("magazyn:nowy", []),
             {"nazwa": "Filtry do kawy", "kategoria": "Spożywcze", "minimum": "1", "ilosc": "2", "lokalizacja": "4",
              "gwarancja": "nie"},
             "Zapis niezaimplementowany (backend)"),
            (("magazyn:nowy", []),
             {"nazwa": "X", "kategoria": "Spożywcze", "ilosc": "1", "kod_polki": "QR-NIE-MA", "gwarancja": "nie", "ean": "12"},
             "Nie ma półki o takim kodzie"),
            (("magazyn:partia", [5]),
             {"ilosc": "1", "kod_polki": "QR-REG-2", "gwarancja": "tak"},
             "Podaj co najmniej jeden termin ochrony"),
            (("magazyn:partia", [2]),
             {"ilosc": "2", "lokalizacja": "6", "gwarancja": "nie", "data_waznosci": _jutro(5)},
             "Zapis niezaimplementowany (backend)"),
            (("magazyn:usun", [1]), {"partia": "1", "calosc": "calosc", "powod": "zuzycie"}, "Zapis niezaimplementowany"),
            (("magazyn:usun", [1]), {"partia": "1", "calosc": "czesc", "ilosc": "50", "powod": "zuzycie"}, "W partii jest tylko"),
            (("magazyn:usun", [1]), {"partia": "1", "calosc": "calosc", "powod": "wyrzucenie"}, "Wybierz, dlaczego"),
            (("magazyn:usun", [1]), {"partia": "1", "calosc": "calosc", "powod": "wypozyczenie"}, "Przejdź do nowego wypożyczenia"),
            (("magazyn:usun", [3]), {"partia": "4", "calosc": "calosc", "powod": "zuzycie"}, "Dodać „Kapsułki do zmywarki” do listy zakupów?"),
            ((("magazyn:wypozyczenie_nowe", [], "?kierunek=ode_mnie")),
             {"przedmiot": "5", "kontakt": "1", "termin_zwrotu": _jutro(7), "przypominaj_co_dni": "3"},
             "Zapis niezaimplementowany"),
            ((("magazyn:wypozyczenie_nowe", [], "?kierunek=ode_mnie")),
             {"przedmiot": "4", "kontakt": "1", "termin_zwrotu": _jutro(7), "przypominaj_co_dni": "3"},
             "niedostępna"),
            ((("magazyn:wypozyczenie_nowe", [], "?kierunek=od_kogos")),
             {"nazwa": "Namiot", "kontakt": "5", "termin_zwrotu": _jutro(-1), "przypominaj_co_dni": "7"},
             "Data zwrotu musi być w przyszłości"),
            (("magazyn:zwrot", [1]), {"stan_ok": "on"}, "Zapis niezaimplementowany"),
            (("magazyn:zwrot", [1]), {}, "Opisz, co jest nie tak"),
            (("magazyn:przedluz", [1]), {"nowa_data": _jutro(30)}, "Zapis niezaimplementowany"),
            (("magazyn:przedluz", [2]), {"nowa_data": _jutro(2)}, "Nowa data musi być po obecnym terminie"),
            (("magazyn:przenies", [1]), {"kod_polki": "QR-SP-2"}, "Zapis niezaimplementowany"),
            (("magazyn:przenies", [1]), {}, "Wybierz lokalizację"),
            (("magazyn:gwarancja_dodaj", []), {"przedmiot": "8", "koniec_producenta": "2028-01-01", "przypomnienie_dni": "30"},
             "Zapis niezaimplementowany"),
            (("magazyn:gwarancja_dodaj", []), {"przedmiot": "8", "przypomnienie_dni": "30"}, "Podaj co najmniej jeden termin"),
            (("magazyn:reklamacja_nowa", []),
             {"gwarancja": "1", "opis": "Nie ładuje", "gdzie": "serwis", "data": _jutro(0)}, "Zapis niezaimplementowany"),
            (("magazyn:reklamacja_nowa", []),
             {"gwarancja": "1", "opis": "Nie ładuje", "gdzie": "serwis", "data": _jutro(3)}, "nie może być w przyszłości"),
            (("magazyn:reklamacja_status", [1]), {"status": "odrzucone"}, "Przy odrzuceniu zapisz notatkę"),
            (("magazyn:reklamacja_status", [1]), {"status": "w_naprawie"}, "Zapis niezaimplementowany"),
            (("magazyn:dodaj_do_listy", [10]), {}, "Zapis niezaimplementowany"),
        ]

    def test_paragon_z_plikiem(self):
        plik = SimpleUploadedFile("paragon.jpg", b"\xff\xd8\xff", content_type="image/jpeg")
        r = self.client.post(reverse("magazyn:szkice", args=["paragon"]), {"zdjecie": plik}, **HX)
        self.assertContains(r, "Szkice do zatwierdzenia")
        zly = SimpleUploadedFile("paragon.exe", b"MZ", content_type="application/octet-stream")
        r = self.client.post(reverse("magazyn:szkice", args=["paragon"]), {"zdjecie": zly}, **HX)
        self.assertContains(r, "Niedozwolony typ pliku")

    def test_nieznane_zrodlo_404(self):
        self.assertEqual(self.client.get(reverse("magazyn:szkice", args=["fax"])).status_code, 404)
        self.assertEqual(self.client.get(reverse("magazyn:karta", args=[999])).status_code, 404)

    def test_kontakty_skrocone(self):
        r = self.client.get(reverse("magazyn:wypozyczenia"))
        self.assertContains(r, "Anna K.")
        self.assertNotContains(r, "Kowalska")
