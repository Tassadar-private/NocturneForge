"""Dane przykładowe modułu Elektronika.

Sekcja „baza danych” w docs/ekrany_modulow.md nie wymienia encji Elektroniki. Kształty poniżej
wynikają z ekranów modułu: Sprzęt (URZADZENIE), Serwis i konserwacja (CZYNNOSC_SERWISOWA),
Projekty DIY (PROJEKT_DIY), Do kupienia (POZYCJA_WISHLISTY + CENA_OFERTY).
Urządzenie wskazuje PRZEDMIOT z magazynu (lokalizacja, gwarancja, paragon, reklamacje).

Każda funkcja publiczna to jedno miejsce do zastąpienia przez backend (BACKEND_TODO.md).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from django.utils import timezone

TYPY = {
    "komputer": "Komputery",
    "telefon": "Telefon",
    "siec": "Sieć",
    "peryferia": "Peryferia",
}

RODZAJE_SERWISU = {
    "czyszczenie": "czyszczenie",
    "bateria": "bateria",
    "firmware": "aktualizacja firmware",
    "inne": "inne",
}

STATUSY_DIY = {
    "pomysl": "pomysł",
    "w_trakcie": "w trakcie",
    "zrobione": "zrobione",
    "wstrzymane": "wstrzymane",
}

PRIORYTETY = {"wysoki": "wysoki", "sredni": "średni", "niski": "niski"}


def _dzis() -> date:
    return timezone.localdate()


@dataclass
class Urzadzenie:
    id: int
    nazwa: str
    typ: str  # klucz TYPY
    model: str
    nr_seryjny: str = ""
    specyfikacja: dict[str, str] = field(default_factory=dict)
    konfiguracja: str = ""  # notatki: hostname, IP, wersja systemu (bez haseł!)
    przedmiot_id: int | None = None  # magazyn.PRZEDMIOT
    data_zakupu: date | None = None


@dataclass
class CzynnoscSerwisowa:
    id: int
    urzadzenie_id: int
    rodzaj: str  # klucz RODZAJE_SERWISU
    opis: str
    co_ile_dni: int | None  # None = jednorazowo
    ostatnio: date | None = None
    zadanie_okresowe_id: int | None = None  # RZECZY OKRESOWE.ZADANIE_OKRESOWE

    @property
    def nastepny(self) -> date | None:
        if self.co_ile_dni and self.ostatnio:
            return self.ostatnio + timedelta(days=self.co_ile_dni)
        return None

    @property
    def zalegle(self) -> bool:
        return bool(self.nastepny and self.nastepny < _dzis())


@dataclass
class ProjektDIY:
    id: int
    nazwa: str
    opis: str
    status: str  # klucz STATUSY_DIY
    czesci: list[tuple[str, bool]] = field(default_factory=list)  # (nazwa, mam?)
    budzet: Decimal | None = None
    projekt_id: int | None = None  # PROJEKTY


@dataclass
class CenaOferty:
    sklep: str
    cena: Decimal
    sprawdzono: date
    link: str = ""


@dataclass
class PozycjaWishlisty:
    id: int
    nazwa: str
    priorytet: str  # klucz PRIORYTETY
    cena_docelowa: Decimal | None = None
    ceny: list[CenaOferty] = field(default_factory=list)
    notatka: str = ""
    moze_byc_prezentem: bool = False  # trafia do panelu Prezenty jako źródło automatyczne

    @property
    def najtaniej(self) -> CenaOferty | None:
        return min(self.ceny, key=lambda c: c.cena) if self.ceny else None

    @property
    def ponizej_celu(self) -> bool:
        n = self.najtaniej
        return bool(n and self.cena_docelowa and n.cena <= self.cena_docelowa)


def _urzadzenia() -> list[Urzadzenie]:
    return [
        Urzadzenie(1, "Laptop służbowy", "komputer", "Lenovo ThinkPad T14 Gen 4", "PF-4XK2N1",
                   {"CPU": "Ryzen 7 PRO 7840U", "RAM": "32 GB", "Dysk": "1 TB NVMe", "Ekran": "14\" 1920×1200"},
                   "Hostname: nf-t14. Windows 11 Pro. BitLocker włączony.", 5, date(2025, 1, 20)),
        Urzadzenie(2, "Komputer stacjonarny", "komputer", "własna konfiguracja",
                   "", {"CPU": "Ryzen 5 7600", "GPU": "RX 7800 XT", "RAM": "32 GB DDR5", "Zasilacz": "750 W"},
                   "Hostname: nf-pc. Dual boot: Windows 11 / Fedora.", None, date(2024, 3, 2)),
        Urzadzenie(3, "Telefon", "telefon", "Pixel 8", "35-209900-176148-1",
                   {"Pamięć": "256 GB", "Bateria": "4575 mAh"}, "Android 17, kopia zapasowa nocą.", None,
                   date(2024, 6, 15)),
        Urzadzenie(4, "Router", "siec", "TP-Link Archer AX55", "22391A00XXXX",
                   {"Wi-Fi": "6 (AX3000)", "Porty": "4× 1 GbE"}, "IP 192.168.1.1, osobna sieć dla gości.", None,
                   date(2023, 9, 1)),
        Urzadzenie(5, "Słuchawki", "peryferia", "Sony WH-1000XM5", "5012345",
                   {"Łączność": "BT 5.2, multipoint"}, "", 8, date(2024, 11, 2)),
        Urzadzenie(6, "Drukarka", "peryferia", "Brother HL-L2350DW", "E78123K",
                   {"Druk": "laser mono, duplex"}, "Wi-Fi, IP 192.168.1.40.", None, date(2022, 2, 10)),
    ]


def _serwis() -> list[CzynnoscSerwisowa]:
    d = _dzis()
    return [
        CzynnoscSerwisowa(1, 1, "czyszczenie", "Przedmuchanie wentylatora", 180, d - timedelta(days=150)),
        CzynnoscSerwisowa(2, 1, "firmware", "BIOS / firmware (Lenovo Vantage)", 90, d - timedelta(days=100), 12),
        CzynnoscSerwisowa(3, 1, "bateria", "Kalibracja i stan baterii", 365, d - timedelta(days=200)),
        CzynnoscSerwisowa(4, 2, "czyszczenie", "Filtry kurzu, pasta na CPU co 2 lata", 120, d - timedelta(days=130)),
        CzynnoscSerwisowa(5, 4, "firmware", "Aktualizacja firmware routera", 60, d - timedelta(days=20), 13),
        CzynnoscSerwisowa(6, 3, "bateria", "Sprawdzić kondycję baterii", 180, d - timedelta(days=90)),
        CzynnoscSerwisowa(7, 6, "inne", "Wymiana tonera", None, d - timedelta(days=300)),
    ]


# TODO(backend): lista URZADZENIE, opcjonalnie po typie (TYPY).
def get_devices(typ: str | None = None) -> list[Urzadzenie]:
    return [u for u in _urzadzenia() if typ is None or u.typ == typ]


# TODO(backend): jedno URZADZENIE po id.
def get_device(id: int) -> Urzadzenie | None:
    return next((u for u in _urzadzenia() if u.id == id), None)


# TODO(backend): czynności serwisowe; urzadzenie_id=None → wszystkie, sortowane po najbliższym terminie.
def get_service(urzadzenie_id: int | None = None) -> list[CzynnoscSerwisowa]:
    lista = [s for s in _serwis() if urzadzenie_id is None or s.urzadzenie_id == urzadzenie_id]
    return sorted(lista, key=lambda s: (s.nastepny is None, s.nastepny or date.max))


# TODO(backend): jedna czynność serwisowa po id.
def get_service_item(id: int) -> CzynnoscSerwisowa | None:
    return next((s for s in _serwis() if s.id == id), None)


# TODO(backend): projekty DIY (PROJEKT_DIY), opcjonalnie po statusie.
def get_diy_projects(status: str | None = None) -> list[ProjektDIY]:
    lista = [
        ProjektDIY(1, "Czujnik temperatury kombuczy", "ESP32 + DS18B20, odczyt do Projektów.", "w_trakcie",
                   [("ESP32 DevKit", True), ("DS18B20 wodoodporny", True), ("Obudowa", False)], Decimal("80"), 1),
        ProjektDIY(2, "Stacja lutownicza – uchwyt", "Wydruk 3D + magnesy.", "pomysl",
                   [("Filament PETG", True), ("Magnesy neodymowe", False)], Decimal("40")),
        ProjektDIY(3, "Pi-hole na Raspberry Pi", "Blokowanie reklam w sieci domowej.", "zrobione",
                   [("Raspberry Pi 4", True), ("Karta SD 32 GB", True)], Decimal("0")),
    ]
    return [p for p in lista if status is None or p.status == status]


# TODO(backend): jeden projekt DIY po id.
def get_diy_project(id: int) -> ProjektDIY | None:
    return next((p for p in get_diy_projects() if p.id == id), None)


# TODO(backend): wishlist z ostatnimi cenami z ofert (porównanie cen), od najwyższego priorytetu.
def get_wishlist() -> list[PozycjaWishlisty]:
    d = _dzis()
    lista = [
        PozycjaWishlisty(1, "Monitor 27\" 1440p", "wysoki", Decimal("1100"), [
            CenaOferty("Sklep A", Decimal("1199.00"), d - timedelta(days=1)),
            CenaOferty("Sklep B", Decimal("1149.99"), d),
            CenaOferty("Sklep C", Decimal("1249.00"), d - timedelta(days=3)),
        ], "IPS, 144 Hz, USB-C z zasilaniem.", moze_byc_prezentem=True),
        PozycjaWishlisty(2, "Dysk NVMe 2 TB", "sredni", Decimal("450"), [
            CenaOferty("Sklep A", Decimal("429.00"), d),
            CenaOferty("Sklep B", Decimal("459.00"), d - timedelta(days=2)),
        ]),
        PozycjaWishlisty(3, "Multimetr", "niski", None, [], "Do projektów DIY.", moze_byc_prezentem=True),
    ]
    kolej = list(PRIORYTETY)
    return sorted(lista, key=lambda p: kolej.index(p.priorytet))


# TODO(backend): jedna pozycja wishlisty po id.
def get_wishlist_item(id: int) -> PozycjaWishlisty | None:
    return next((p for p in get_wishlist() if p.id == id), None)
