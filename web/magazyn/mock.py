"""Dane przykładowe modułu magazyn.

Encje z docs/ekrany_modulow.md („baza danych”): PRZEDMIOT, PARTIA (ilość, ważność, cena), RUCH (historia),
WYPOZYCZENIE (loans), GWARANCJA, REKLAMACJA. KONTAKT i LOKALIZACJA pochodzą z wspolne.mock.

Każda funkcja publiczna = jedno miejsce do zastąpienia przez backend (BACKEND_TODO.md).
"""

from __future__ import annotations

import difflib
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from django.utils import timezone

from wspolne import mock as wspolne_mock

POWODY_USUNIECIA = {
    "zuzycie": "zużycie",
    "wyrzucenie": "wyrzucenie",
    "sprzedaz": "sprzedaż / oddanie",
    "wypozyczenie": "wypożyczenie",
    "korekta": "pomyłka w danych (korekta)",
}
TYPY_RUCHU = {
    "dodanie": "dodanie", "zuzycie": "zużycie", "wyrzucenie": "wyrzucenie", "sprzedaz": "sprzedaż / oddanie",
    "wypozyczenie": "wypożyczenie", "zwrot": "zwrot", "korekta": "korekta", "przeniesienie": "przeniesienie",
}
STATUSY_REKLAMACJI = {
    "zgloszone": "zgłoszone",
    "w_naprawie": "w naprawie",
    "naprawione": "naprawione / wymienione",
    "odrzucone": "odrzucone",
}
ZRODLA_SZKICOW = {"mail": "Maile z zamówieniami", "link": "Link do produktu", "paragon": "Skan paragonu"}


@dataclass
class Partia:
    id: int
    przedmiot_id: int
    ilosc: Decimal
    data_waznosci: date | None
    cena: Decimal | None
    data_zakupu: date


@dataclass
class Przedmiot:
    id: int
    nazwa: str
    kategoria: str
    lokalizacja_id: int
    jednostka: str = "szt."
    minimum: Decimal = Decimal(0)
    ean: str = ""
    kod_qr: str = ""
    tagi: list[str] = field(default_factory=list)
    zdjecia: list[str] = field(default_factory=list)  # nazwy plików (przedmiot, miejsce)
    ma_dokumenty: bool = False
    partie: list[Partia] = field(default_factory=list)

    @property
    def ilosc(self) -> Decimal:
        return sum((p.ilosc for p in self.partie), Decimal(0))

    @property
    def ponizej_minimum(self) -> bool:
        return self.minimum > 0 and self.ilosc < self.minimum

    @property
    def najblizsza_waznosc(self) -> date | None:
        daty = [p.data_waznosci for p in self.partie if p.data_waznosci and p.ilosc > 0]
        return min(daty) if daty else None

    @property
    def lokalizacja(self) -> str:
        return wspolne_mock.sciezka_lokalizacji(self.lokalizacja_id)


@dataclass
class Ruch:
    id: int
    przedmiot_id: int
    typ: str  # klucz z TYPY_RUCHU
    ilosc: Decimal
    data: date
    notatka: str = ""
    kontakt_id: int | None = None
    kwota: Decimal | None = None
    do_statystyk: bool = True  # korekta = False


@dataclass
class Wypozyczenie:
    id: int
    kierunek: str  # "ode_mnie" | "od_kogos"
    nazwa: str
    kontakt_id: int
    data_wydania: date
    termin_zwrotu: date
    przedmiot_id: int | None = None
    przypominaj_co_dni: int = 7
    stan_przy_wydaniu: str = ""
    data_zwrotu: date | None = None
    stan_przy_zwrocie: str = ""

    @property
    def po_terminie(self) -> bool:
        return self.data_zwrotu is None and self.termin_zwrotu < timezone.localdate()

    @property
    def kontakt(self):
        return next((k for k in wspolne_mock.get_contacts() if k.id == self.kontakt_id), None)


@dataclass
class Gwarancja:
    id: int
    przedmiot_id: int
    nazwa: str
    koniec_producenta: date | None
    koniec_sklepu: date | None  # reklamacja w sklepie (rękojmia)
    nr_seryjny: str = ""
    dokumenty: list[str] = field(default_factory=list)
    przypomnienie_dni: int = 30

    @property
    def koniec_ochrony(self) -> date | None:
        daty = [d for d in (self.koniec_producenta, self.koniec_sklepu) if d]
        return max(daty) if daty else None

    @property
    def status(self) -> str:
        """aktywna | konczy_sie | wygasla"""
        k = self.koniec_ochrony
        dzis = timezone.localdate()
        if not k or k < dzis:
            return "wygasla"
        if (k - dzis).days <= self.przypomnienie_dni:
            return "konczy_sie"
        return "aktywna"


@dataclass
class Reklamacja:
    id: int
    gwarancja_id: int
    opis: str
    gdzie: str
    data: date
    nr_zgloszenia: str
    status: str  # klucz z STATUSY_REKLAMACJI
    notatka: str = ""


@dataclass
class Szkic:
    id: int
    zrodlo: str  # klucz z ZRODLA_SZKICOW
    nazwa: str
    ilosc: Decimal
    cena: Decimal | None
    ean: str = ""
    pewnosc: int = 90  # % rozpoznania
    opis_zrodla: str = ""


@dataclass
class PozycjaListy:
    id: int
    nazwa: str
    ilosc: Decimal
    przedmiot_id: int | None = None
    odhaczona: bool = False


STATUSY_GWARANCJI = {"aktywna": "aktywna", "konczy_sie": "kończy się", "wygasla": "wygasła"}


def _dzis() -> date:
    return timezone.localdate()


def _przedmioty() -> list[Przedmiot]:
    d = _dzis()
    D = Decimal
    p = [
        Przedmiot(1, "Makaron penne", "Spożywcze", 4, "op.", D(2), "5900001000011", "", ["spiżarnia", "makaron"],
                  ["penne.jpg", "polka_gorna.jpg"]),
        Przedmiot(2, "Mleko 2%", "Spożywcze", 6, "l", D(2), "5900002000028", "", ["nabiał"]),
        Przedmiot(3, "Kapsułki do zmywarki", "Chemia", 5, "szt.", D(20), "5900003000035", "", ["kuchnia"]),
        Przedmiot(4, "Wiertarka udarowa", "Narzędzia", 11, "szt.", D(0), "4000004000042", "QR-WIERT", ["warsztat"],
                  ["wiertarka.jpg"], True),
        Przedmiot(5, "Laptop ThinkPad T14", "Elektronika", 9, "szt.", D(0), "", "QR-LAPTOP", ["praca", "IT"],
                  ["laptop.jpg"], True),
        Przedmiot(6, "Herbata czarna", "Spożywcze", 4, "op.", D(1), "5900006000066", "", ["kombucza"]),
        Przedmiot(7, "Cukier", "Spożywcze", 4, "kg", D(1), "5900007000073", "", ["kombucza"]),
        Przedmiot(8, "Słuchawki Sony WH-1000XM5", "Elektronika", 9, "szt.", D(0), "4548736000088", "QR-SLUCH",
                  ["audio"], [], True),
        Przedmiot(9, "Baterie AA", "Elektronika", 11, "szt.", D(8), "5900009000097", "", ["zapas"]),
        Przedmiot(10, "Kawa ziarnista", "Spożywcze", 4, "kg", D(1), "5900010000106", "", ["kawa"]),
    ]
    partie = [
        Partia(1, 1, D(1), d + timedelta(days=200), D("6.49"), d - timedelta(days=30)),
        Partia(2, 1, D(2), d + timedelta(days=400), D("5.99"), d - timedelta(days=5)),
        Partia(3, 2, D(1), d + timedelta(days=3), D("4.29"), d - timedelta(days=2)),
        Partia(4, 3, D(12), None, D("0.89"), d - timedelta(days=60)),
        Partia(5, 4, D(1), None, D("389.00"), date(2025, 5, 10)),
        Partia(6, 5, D(1), None, D("5899.00"), date(2025, 1, 20)),
        Partia(7, 6, D(2), d + timedelta(days=500), D("12.99"), d - timedelta(days=90)),
        Partia(8, 7, D("0.5"), d + timedelta(days=700), D("3.99"), d - timedelta(days=40)),
        Partia(9, 8, D(1), None, D("1399.00"), date(2024, 11, 2)),
        Partia(10, 9, D(4), date(2030, 1, 1), D("1.50"), d - timedelta(days=100)),
        Partia(11, 10, D(0), d - timedelta(days=10), D("54.00"), d - timedelta(days=120)),
    ]
    for przedmiot in p:
        przedmiot.partie = [x for x in partie if x.przedmiot_id == przedmiot.id]
    return p


def _ruchy() -> list[Ruch]:
    d = _dzis()
    D = Decimal
    return [
        Ruch(1, 1, "dodanie", D(2), d - timedelta(days=5), "zakupy Biedronka"),
        Ruch(2, 1, "zuzycie", D(1), d - timedelta(days=2), "obiad"),
        Ruch(3, 4, "wypozyczenie", D(1), d - timedelta(days=12), "", 1),
        Ruch(4, 10, "zuzycie", D(1), d - timedelta(days=10), "ostatnie opakowanie"),
        Ruch(5, 2, "wyrzucenie", D(1), d - timedelta(days=20), "przeterminowane"),
        Ruch(6, 3, "korekta", D(-2), d - timedelta(days=15), "pomyłka przy liczeniu", do_statystyk=False),
        Ruch(7, 11, "sprzedaz", D(1), d - timedelta(days=300), "sprzedany na OLX", 1, D("120.00")),
    ]


# ------------------------------------------------------------------ przedmioty

# TODO(backend): przedmioty (PRZEDMIOT + PARTIA) z filtrami: kategoria, tag, lokalizacja (wraz z podrzędnymi).
def get_items(kategoria: str | None = None, tag: str | None = None, lokalizacja_id: int | None = None) -> list[Przedmiot]:
    wynik = _przedmioty()
    if kategoria:
        wynik = [p for p in wynik if p.kategoria == kategoria]
    if tag:
        wynik = [p for p in wynik if tag in p.tagi]
    if lokalizacja_id:
        poddrzewo = _poddrzewo(lokalizacja_id)
        wynik = [p for p in wynik if p.lokalizacja_id in poddrzewo]
    return wynik


def _poddrzewo(lok_id: int) -> set[int]:
    lok = wspolne_mock.get_locations()
    wynik = {lok_id}
    zmiana = True
    while zmiana:
        zmiana = False
        for l in lok:
            if l.rodzic_id in wynik and l.id not in wynik:
                wynik.add(l.id)
                zmiana = True
    return wynik


# TODO(backend): jeden przedmiot z partiami (None, gdy brak).
def get_item(id: int) -> Przedmiot | None:
    return next((p for p in _przedmioty() if p.id == id), None)


# TODO(backend): wyszukiwanie po nazwie z tolerancją literówek (np. pg_trgm). Tu: difflib.
def search_items(q: str, limit: int = 20) -> list[Przedmiot]:
    q = (q or "").strip().lower()
    if not q:
        return []
    wynik = []
    for p in _przedmioty():
        nazwa = p.nazwa.lower()
        if q in nazwa or any(difflib.SequenceMatcher(None, q, slowo).ratio() >= 0.75 for slowo in nazwa.split()):
            wynik.append(p)
    return wynik[:limit]


# TODO(backend): podpowiedzi przy pisaniu (nazwy przedmiotów, także po literówkach).
def suggest_names(q: str, limit: int = 6) -> list[str]:
    nazwy = [p.nazwa for p in _przedmioty()]
    q = (q or "").strip()
    if len(q) < 2:
        return []
    trafne = [n for n in nazwy if q.lower() in n.lower()]
    podobne = difflib.get_close_matches(q, nazwy, n=limit, cutoff=0.4)
    return list(dict.fromkeys(trafne + podobne))[:limit]


# TODO(backend): przedmiot po kodzie QR (przedmiot albo półka/pudełko) lub EAN.
def find_by_code(kod: str) -> list[Przedmiot]:
    kod = (kod or "").strip().upper()
    if not kod:
        return []
    wynik = [p for p in _przedmioty() if kod in (p.ean.upper(), p.kod_qr.upper())]
    if not wynik:
        lok = next((l for l in wspolne_mock.get_locations() if l.kod_qr.upper() == kod), None)
        if lok:
            wynik = get_items(lokalizacja_id=lok.id)
    return wynik


# TODO(backend): historia ruchów (RUCH) przedmiotu, najnowsze pierwsze.
def get_movements(przedmiot_id: int) -> list[Ruch]:
    return sorted([r for r in _ruchy() if r.przedmiot_id == przedmiot_id], key=lambda r: r.data, reverse=True)


# TODO(backend): „Było kiedyś?” — ruchy przedmiotów o podobnej nazwie, których już nie ma (ilość 0 lub usunięte).
def get_past_history(q: str) -> list[tuple[str, Ruch]]:
    q = (q or "").strip().lower()
    historia = {11: "Stary telefon Samsung"}
    for p in _przedmioty():
        if p.ilosc == 0:
            historia[p.id] = p.nazwa
    wynik = []
    for pid, nazwa in historia.items():
        if q and (q in nazwa.lower() or difflib.SequenceMatcher(None, q, nazwa.lower()).ratio() > 0.5):
            wynik += [(nazwa, r) for r in _ruchy() if r.przedmiot_id == pid]
    return wynik


# TODO(backend): przedmioty poniżej minimum (do listy zakupów).
def get_low_stock() -> list[Przedmiot]:
    return [p for p in _przedmioty() if p.ponizej_minimum]


# TODO(backend): partie, którym kończy się termin w ciągu `dni` dni.
def get_expiring(dni: int = 7) -> list[tuple[Przedmiot, Partia]]:
    granica = _dzis() + timedelta(days=dni)
    return [(p, b) for p in _przedmioty() for b in p.partie
            if b.ilosc > 0 and b.data_waznosci and b.data_waznosci <= granica]


# TODO(backend): kategorie i tagi do filtrów.
def get_categories() -> list[str]:
    return [k.nazwa for k in wspolne_mock.get_categories("magazyn")]


def get_tags() -> list[str]:
    return sorted({t for p in _przedmioty() for t in p.tagi})


# TODO(backend): lokalizacje (dom › pokój › szafa › półka) — z wspolne.
def get_locations():
    return wspolne_mock.get_locations()


# ------------------------------------------------------------------ dodawanie

# TODO(backend): szkice z agenta Magazyn (Gmail API, OCR paragonu, parser linku) do zatwierdzenia.
def get_drafts(zrodlo: str | None = None) -> list[Szkic]:
    D = Decimal
    szkice = [
        Szkic(1, "mail", "Kawa ziarnista 1 kg", D(2), D("54.00"), "5900010000106", 97, "Zamówienie #A-1029 (sklep internetowy)"),
        Szkic(2, "mail", "Filtry do kawy", D(1), D("9.99"), "", 81, "Zamówienie #A-1029"),
        Szkic(3, "paragon", "Mleko 2% 1 l", D(4), D("4.29"), "5900002000028", 88, "Paragon 17.12, Lidl"),
        Szkic(4, "paragon", "Makaron pene", D(2), D("5.99"), "", 64, "Paragon 17.12, Lidl"),
        Szkic(5, "link", "Ładowarka USB-C 65 W", D(1), D("149.00"), "6941000000123", 95, "sklep.example/ladowarka-65w"),
    ]
    return [s for s in szkice if zrodlo is None or s.zrodlo == zrodlo]


def get_draft(id: int) -> Szkic | None:
    return next((s for s in get_drafts() if s.id == id), None)


# TODO(backend): lista zakupów (wspólna z modułem Jedzenie).
def get_shopping_list() -> list[PozycjaListy]:
    D = Decimal
    return [
        PozycjaListy(1, "Mleko 2%", D(2), 2, True),
        PozycjaListy(2, "Kapsułki do zmywarki", D(30), 3, True),
        PozycjaListy(3, "Kawa ziarnista", D(1), 10, False),
        PozycjaListy(4, "Pomidory", D("0.5"), None, False),
    ]


# ------------------------------------------------------------------ wypożyczenia

def _wypozyczenia() -> list[Wypozyczenie]:
    d = _dzis()
    return [
        Wypozyczenie(1, "ode_mnie", "Wiertarka udarowa", 1, d - timedelta(days=12), d - timedelta(days=2), 4, 3,
                     "Bez rys, komplet wierteł"),
        Wypozyczenie(2, "od_kogos", "Namiot 4-osobowy", 5, d - timedelta(days=4), d + timedelta(days=10), None, 7,
                     "Jedna szpilka wygięta"),
        Wypozyczenie(3, "ode_mnie", "Książka: Sieci komputerowe", 1, d - timedelta(days=20), d + timedelta(days=3)),
        Wypozyczenie(4, "ode_mnie", "Słuchawki Sony", 1, d - timedelta(days=80), d - timedelta(days=60), 8,
                     data_zwrotu=d - timedelta(days=61), stan_przy_zwrocie="OK"),
    ]


# TODO(backend): wypożyczenia (WYPOZYCZENIE); aktywne=True → bez zwrotu, po terminie na górze.
def get_loans(aktywne: bool = True) -> list[Wypozyczenie]:
    w = [x for x in _wypozyczenia() if (x.data_zwrotu is None) == aktywne]
    return sorted(w, key=lambda x: (not x.po_terminie, x.termin_zwrotu))


# TODO(backend): jedno wypożyczenie (None, gdy brak).
def get_loan(id: int) -> Wypozyczenie | None:
    return next((x for x in _wypozyczenia() if x.id == id), None)


# TODO(backend): czy przedmiot można wydać (nie jest wypożyczony, ilość > 0).
def is_item_available(przedmiot_id: int) -> bool:
    p = get_item(przedmiot_id)
    zajete = {x.przedmiot_id for x in get_loans(True) if x.kierunek == "ode_mnie"}
    return bool(p and p.ilosc > 0 and przedmiot_id not in zajete)


# TODO(backend): komu wypożyczony jest przedmiot (aktywne wypożyczenie) albo None.
def get_item_loan(przedmiot_id: int) -> Wypozyczenie | None:
    return next((x for x in get_loans(True) if x.przedmiot_id == przedmiot_id and x.kierunek == "ode_mnie"), None)


# ------------------------------------------------------------------ gwarancje

def _gwarancje() -> list[Gwarancja]:
    d = _dzis()
    return [
        Gwarancja(1, 5, "Laptop ThinkPad T14", date(2028, 1, 20), date(2027, 1, 20), "PF3XYZ12", ["faktura_laptop.pdf"]),
        Gwarancja(2, 8, "Słuchawki Sony WH-1000XM5", d + timedelta(days=20), d + timedelta(days=20), "S01-998877",
                  ["paragon_sluchawki.jpg"]),
        Gwarancja(3, 4, "Wiertarka udarowa", date(2027, 5, 10), date(2027, 5, 10), "WD-5521", ["paragon_wiertarka.jpg"]),
        Gwarancja(4, 11, "Stary telefon Samsung", date(2024, 3, 1), date(2024, 3, 1), "R58M1234", ["faktura_tel.pdf"]),
    ]


# TODO(backend): gwarancje posortowane po końcu ochrony; archiwum=True → tylko wygasłe i zakończone.
def get_warranties(archiwum: bool = False) -> list[Gwarancja]:
    g = [x for x in _gwarancje() if (x.status == "wygasla") == archiwum]
    return sorted(g, key=lambda x: x.koniec_ochrony or date.max)


def get_warranty(id: int) -> Gwarancja | None:
    return next((x for x in _gwarancje() if x.id == id), None)


# TODO(backend): gwarancja przedmiotu (None, gdy brak).
def get_item_warranty(przedmiot_id: int) -> Gwarancja | None:
    return next((x for x in _gwarancje() if x.przedmiot_id == przedmiot_id), None)


# TODO(backend): reklamacje / naprawy (REKLAMACJA) z bieżącym statusem.
def get_claims() -> list[Reklamacja]:
    d = _dzis()
    return [
        Reklamacja(1, 2, "Lewa muszla trzeszczy przy ANC", "sklep internetowy", d - timedelta(days=9), "RMA-77231", "zgloszone"),
        Reklamacja(2, 1, "Nie ładuje przez USB-C", "serwis producenta", d - timedelta(days=30), "SRV-55120", "w_naprawie",
                   "Kurier odebrał laptopa."),
        Reklamacja(3, 3, "Iskrzy przy uruchomieniu", "Castorama", d - timedelta(days=200), "R-1022", "naprawione",
                   "Wymieniono szczotki."),
    ]


def get_claim(id: int) -> Reklamacja | None:
    return next((r for r in get_claims() if r.id == id), None)
