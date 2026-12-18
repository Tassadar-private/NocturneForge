"""Dane przykładowe modułu rzeczy_okresowe.

Encje (docs/ekrany_modulow.md, „baza danych”): ZADANIE_OKRESOWE (rodzaj powtarzania), WYKONANIE, NAWYK,
LEK (pola szyfrowane). Leki w listach i powiadomieniach mają tylko etykietę zastępczą (bez nazwy leku).

Każda funkcja publiczna = jedno miejsce do zastąpienia przez backend (BACKEND_TODO.md).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, time, timedelta
from decimal import Decimal

from django.utils import timezone

from wspolne import mock as wspolne_mock

KATEGORIE = {
    "zdrowie": "Zdrowie",
    "dom": "Dom",
    "auto": "Auto",
    "dokumenty": "Dokumenty",
    "finanse": "Finanse",
    "it": "IT",
    "ludzie": "Ludzie",
    "zwierzeta": "Zwierzęta",
}

RODZAJE = {
    "staly": ("Stały kalendarz", "Np. 10. każdego miesiąca"),
    "odstep": ("Od wykonania", "Np. 90 dni od ostatniego"),
    "licznik": ("Licznik", "Np. co 15 000 km"),
    "waznosc": ("Ważność", "Data wygaśnięcia (dokument, polisa)"),
    "sezon": ("Sezon", "Okno dat, opcjonalnie warunek pogody"),
    "zapas": ("Zapas", "Powiązanie z magazynem, zużycie dzienne"),
}

WYNIKI = {"zrobione": "zrobione", "przelozone": "przełożone", "pominiete": "pominięte"}


@dataclass
class ZadanieOkresowe:
    id: int
    nazwa: str
    kategoria: str  # klucz z KATEGORIE
    rodzaj: str  # klucz z RODZAJE
    regula: str  # czytelny opis reguły
    nastepny_termin: date
    przypomnienie_dni: int = 3
    eskalacja: str = "brak"  # "brak" | "codziennie" | "co_godzine"
    koszt_roczny: Decimal = Decimal("0")
    powiazanie: str = ""  # przedmiot / osoba / kalendarz (opis)
    ostatnie_wykonanie: date | None = None
    wrazliwe: bool = False  # np. zdrowie: w listach bez szczegółów

    @property
    def dni_do_terminu(self) -> int:
        return (self.nastepny_termin - timezone.localdate()).days

    @property
    def zalegle(self) -> bool:
        return self.dni_do_terminu < 0


@dataclass
class Wykonanie:
    id: int
    zadanie_id: int
    data: date
    wynik: str  # klucz z WYNIKI
    notatka: str = ""


@dataclass
class Nawyk:
    id: int
    nazwa: str
    cel_tygodniowy: int
    wykonane_w_tygodniu: int
    seria_tygodni: int
    dni: list[bool] = field(default_factory=lambda: [False] * 7)  # pn..nd bieżącego tygodnia


@dataclass
class Lek:
    """Pole `nazwa` jest wrażliwe (szyfrowane w bazie). W interfejsie używamy `etykieta`."""

    id: int
    etykieta: str  # np. „Lek A” — bez nazwy leku
    nazwa: str  # TYLKO szczegóły po zalogowaniu; nie trafia do list ani powiadomień
    godziny: list[time]
    zapas_szt: int
    dawka_szt: int = 1
    recepta_do: date | None = None

    @property
    def dzienne_zuzycie(self) -> int:
        return self.dawka_szt * len(self.godziny)

    @property
    def zapas_dni(self) -> int:
        return self.zapas_szt // max(self.dzienne_zuzycie, 1)

    @property
    def malo(self) -> bool:
        return self.zapas_dni <= 7


@dataclass
class Dawka:
    lek_id: int
    etykieta: str
    godzina: time
    status: str  # "przyjeta" | "oczekuje" | "pozniej" | "pominieta"


@dataclass
class ZadanieWzgledne:
    dni: int  # ujemne = przed datą, dodatnie = po
    tresc: str


@dataclass
class SzablonWyjazdu:
    id: int
    nazwa: str
    rodzaj: str  # "wyjazd" | "wydarzenie"
    zadania: list[ZadanieWzgledne]
    checklista: list[str]  # pakowanie (pozycje z magazynu)


@dataclass
class PozycjaKosztu:
    zadanie: str
    kategoria: str
    kwota: Decimal


def _dzis() -> date:
    return timezone.localdate()


def _zadania() -> list[ZadanieOkresowe]:
    d = _dzis()
    return [
        ZadanieOkresowe(1, "Czynsz za mieszkanie", "finanse", "staly", "10. każdego miesiąca", d - timedelta(days=2),
                        3, "codziennie", Decimal("2400") * 12, "Kalendarz, przelew", d - timedelta(days=33)),
        ZadanieOkresowe(2, "Wymiana filtra wody", "dom", "odstep", "co 90 dni od ostatniej wymiany", d,
                        7, "brak", Decimal("160"), "Magazyn: filtr Brita", d - timedelta(days=90)),
        ZadanieOkresowe(3, "Wymiana oleju", "auto", "licznik", "co 15 000 km (teraz 142 300 km)", d + timedelta(days=12),
                        14, "brak", Decimal("450"), "Auto: Skoda", d - timedelta(days=300)),
        ZadanieOkresowe(4, "Dowód osobisty", "dokumenty", "waznosc", "ważny do 30.03.2027", date(2027, 3, 30),
                        60, "codziennie", Decimal("0"), "Dokumenty"),
        ZadanieOkresowe(5, "Opony letnie", "auto", "sezon", "1.04–30.04, gdy > 7 °C przez tydzień", date(2027, 4, 1),
                        7, "brak", Decimal("200"), "Magazyn: opony, kontakt: wulkanizacja"),
        ZadanieOkresowe(6, "Karma dla kota", "zwierzeta", "zapas", "zużycie 80 g/dzień, zapas na 5 dni", d + timedelta(days=1),
                        3, "brak", Decimal("1200"), "Magazyn: karma sucha"),
        ZadanieOkresowe(7, "Kontrola u lekarza", "zdrowie", "odstep", "co 365 dni", d - timedelta(days=5),
                        14, "codziennie", Decimal("250"), "Kalendarz", d - timedelta(days=370), wrazliwe=True),
        ZadanieOkresowe(8, "Odnowienie domeny", "it", "staly", "co rok, 15 stycznia", date(2027, 1, 15),
                        30, "brak", Decimal("60"), "Finanse"),
        ZadanieOkresowe(9, "Telefon do babci", "ludzie", "odstep", "co 7 dni", d,
                        0, "brak", Decimal("0"), "Kontakt: babcia"),
        ZadanieOkresowe(10, "Test odtwarzania kopii", "it", "odstep", "co 30 dni (Security: backupy)", d + timedelta(days=4),
                        3, "brak", Decimal("0"), "Agenci: kontrola chmury"),
    ]


# TODO(backend): zadania na dziś i zaległe ze wszystkich kategorii, najstarsze pierwsze.
def get_today_and_overdue(dzien: date | None = None) -> list[ZadanieOkresowe]:
    dzien = dzien or _dzis()
    return sorted((z for z in _zadania() if z.nastepny_termin <= dzien), key=lambda z: z.nastepny_termin)


# TODO(backend): najbliższe zadania (po dziś) w horyzoncie dni.
def get_upcoming(dni: int = 30) -> list[ZadanieOkresowe]:
    d = _dzis()
    return sorted((z for z in _zadania() if d < z.nastepny_termin <= d + timedelta(days=dni)),
                  key=lambda z: z.nastepny_termin)


# TODO(backend): jedno zadanie po id (None, gdy brak).
def get_task(id: int) -> ZadanieOkresowe | None:
    return next((z for z in _zadania() if z.id == id), None)


# TODO(backend): historia WYKONANIE zadania, najnowsze pierwsze.
def get_task_history(zadanie_id: int) -> list[Wykonanie]:
    d = _dzis()
    return [
        Wykonanie(1, zadanie_id, d - timedelta(days=33), "zrobione"),
        Wykonanie(2, zadanie_id, d - timedelta(days=64), "przelozone", "przełożone o 2 dni"),
        Wykonanie(3, zadanie_id, d - timedelta(days=95), "pominiete", "urlop"),
    ]


# TODO(backend): następny termin po akcji (zrobione / pominięte) liczony według rodzaju powtarzania.
def compute_next_due(zadanie_id: int, wykonano: date) -> date | None:
    z = get_task(zadanie_id)
    if not z:
        return None
    kroki = {"staly": 30, "odstep": 90, "licznik": 180, "waznosc": 3650, "sezon": 365, "zapas": 14}
    return wykonano + timedelta(days=kroki.get(z.rodzaj, 30))


# TODO(backend): przedmioty z magazynu do powiązań (rodzaj „zapas”).
def get_stock_items() -> list[tuple[int, str]]:
    return [(1, "Filtr Brita"), (2, "Karma sucha dla kota"), (3, "Tabletki do zmywarki"), (4, "Kawa ziarnista")]


# TODO(backend): osoby do powiązań (KONTAKT).
def get_people() -> list[tuple[int, str]]:
    return [(k.id, f"{k.imie} {k.nazwisko[:1]}.") for k in wspolne_mock.get_contacts()]


# ---------------------------------------------------------------- leki

def _leki() -> list[Lek]:
    return [
        Lek(1, "Lek A", "[zaszyfrowane]", [time(8), time(20)], 10, 1, _dzis() + timedelta(days=40)),
        Lek(2, "Lek B", "[zaszyfrowane]", [time(8)], 56, 1, _dzis() + timedelta(days=5)),
        Lek(3, "Suplement C", "[zaszyfrowane]", [time(13)], 90, 1),
    ]


# TODO(backend): leki użytkownika (LEK). Pole nazwa odszyfrowywane tylko w szczegółach po zalogowaniu.
def get_medications() -> list[Lek]:
    return _leki()


# TODO(backend): jeden lek po id.
def get_medication(id: int) -> Lek | None:
    return next((l for l in _leki() if l.id == id), None)


# TODO(backend): plan dawek na dzień ze statusami potwierdzeń.
def get_dose_schedule(dzien: date | None = None) -> list[Dawka]:
    teraz = timezone.localtime().time()
    wynik = []
    for l in _leki():
        for g in l.godziny:
            status = "przyjeta" if g < teraz and l.id != 2 else "oczekuje"
            if l.id == 2 and g < teraz:
                status = "pozniej"
            wynik.append(Dawka(l.id, l.etykieta, g, status))
    return sorted(wynik, key=lambda x: x.godzina)


# TODO(backend): historia przyjęć leku (ostatnie dni).
def get_medication_history(lek_id: int, dni: int = 7) -> list[tuple[date, int, int]]:
    """[(dzień, przyjęte, zaplanowane)]"""
    l = get_medication(lek_id)
    plan = len(l.godziny) if l else 1
    return [(_dzis() - timedelta(days=i), plan if i % 4 else max(plan - 1, 0), plan) for i in range(1, dni + 1)]


# ---------------------------------------------------------------- szablony, nawyki, koszty

def _szablony() -> list[SzablonWyjazdu]:
    return [
        SzablonWyjazdu(1, "Wyjazd w góry (weekend)", "wyjazd", [
            ZadanieWzgledne(-14, "Zarezerwuj nocleg"),
            ZadanieWzgledne(-7, "Sprawdź prognozę i warunki na szlakach"),
            ZadanieWzgledne(-2, "Naładuj powerbank i latarkę"),
            ZadanieWzgledne(-1, "Spakuj plecak"),
            ZadanieWzgledne(1, "Rozpakuj, wypierz rzeczy"),
            ZadanieWzgledne(2, "Rozlicz koszty (Finanse)"),
        ], ["Buty trekkingowe", "Kurtka przeciwdeszczowa", "Czołówka", "Powerbank", "Apteczka", "Termos"]),
        SzablonWyjazdu(2, "Wyjazd służbowy", "wyjazd", [
            ZadanieWzgledne(-5, "Bilety i hotel"),
            ZadanieWzgledne(-1, "Laptop, ładowarki, dokumenty"),
            ZadanieWzgledne(3, "Rozliczenie delegacji"),
        ], ["Laptop", "Ładowarka", "Adapter HDMI", "Koszule"]),
        SzablonWyjazdu(3, "Urodziny / impreza", "wydarzenie", [
            ZadanieWzgledne(-10, "Kup prezent"),
            ZadanieWzgledne(-1, "Kartka i pakowanie prezentu"),
        ], ["Prezent", "Kartka"]),
    ]


# TODO(backend): szablony wyjazdów i wydarzeń.
def get_trip_templates() -> list[SzablonWyjazdu]:
    return _szablony()


# TODO(backend): jeden szablon po id.
def get_trip_template(id: int) -> SzablonWyjazdu | None:
    return next((s for s in _szablony() if s.id == id), None)


# TODO(backend): nawyki z postępem bieżącego tygodnia i serią.
def get_habits() -> list[Nawyk]:
    return [
        Nawyk(1, "Trening", 3, 2, 6, [True, False, True, False, False, False, False]),
        Nawyk(2, "Czytanie 20 min", 5, 4, 11, [True, True, False, True, True, False, False]),
        Nawyk(3, "Nauka (blok)", 4, 1, 0, [False, True, False, False, False, False, False]),
    ]


# TODO(backend): koszty roczne zadań okresowych (z ZADANIE_OKRESOWE.koszt_roczny i faktycznych TRANSAKCJA).
def get_annual_costs(rok: int) -> list[PozycjaKosztu]:
    return [PozycjaKosztu(z.nazwa, z.kategoria, z.koszt_roczny) for z in _zadania() if z.koszt_roczny]
