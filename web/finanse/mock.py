"""Dane przykładowe modułu finanse.

Encje (sekcja „baza danych”): TRANSAKCJA (kwota, kategoria, źródło), BUDZET.
Dodatkowo widoki pochodne: subskrypcje, koszt VPS z alertem budżetu, cele oszczędnościowe,
podsumowania miesiąca i roku. Kwoty: Decimal, PLN. Wydatki jako kwoty dodatnie z typem „wydatek”.

Każda funkcja publiczna = jedno miejsce do zastąpienia przez backend (BACKEND_TODO.md).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from django.utils import timezone

from wspolne import mock as wspolne_mock

D = Decimal

# źródło transakcji: skąd przyszła (ręcznie, import z banku, magazyn, rzeczy okresowe, elektronika…)
ZRODLA = {
    "reczne": "ręcznie", "bank": "import z banku", "magazyn": "zakupy z magazynu",
    "rzeczy_okresowe": "rzeczy okresowe", "elektronika": "elektronika", "nieruchomosc": "nieruchomość",
    "praca": "praca", "vps": "VPS",
}
TYPY = {"przychod": "przychód", "staly": "wydatek stały", "zmienny": "wydatek zmienny", "oszczednosc": "oszczędności"}
MIESIACE = ["styczeń", "luty", "marzec", "kwiecień", "maj", "czerwiec", "lipiec", "sierpień", "wrzesień",
            "październik", "listopad", "grudzień"]


@dataclass
class Transakcja:
    id: int
    data: date
    kwota: Decimal
    typ: str  # klucz z TYPY
    kategoria: str
    zrodlo: str  # klucz z ZRODLA
    opis: str


@dataclass
class Budzet:
    miesiac: str  # "RRRR-MM"
    kategoria: str
    plan: Decimal
    wykonanie: Decimal

    @property
    def procent(self) -> int:
        return int(self.wykonanie * 100 / self.plan) if self.plan else 0

    @property
    def przekroczony(self) -> bool:
        return self.wykonanie > self.plan

    @property
    def zostalo(self) -> Decimal:
        return self.plan - self.wykonanie


@dataclass
class Subskrypcja:
    id: int
    nazwa: str
    kwota: Decimal
    okres: str  # "mies." | "rok"
    nastepna: date
    kategoria: str

    @property
    def miesiecznie(self) -> Decimal:
        return (self.kwota / 12).quantize(D("0.01")) if self.okres == "rok" else self.kwota


@dataclass
class KosztVPS:
    miesiac: str
    zuzycie: Decimal  # dotychczas w miesiącu
    prognoza: Decimal  # na koniec miesiąca
    budzet: Decimal
    pozycje: list[tuple[str, Decimal]]  # (usługa, kwota)

    @property
    def alert(self) -> bool:
        return self.prognoza > self.budzet

    @property
    def procent(self) -> int:
        return int(self.prognoza * 100 / self.budzet) if self.budzet else 0


@dataclass
class CelOszczednosciowy:
    id: int
    nazwa: str
    cel: Decimal
    zebrane: Decimal
    termin: date | None
    miesiecznie: Decimal

    @property
    def procent(self) -> int:
        return min(100, int(self.zebrane * 100 / self.cel)) if self.cel else 0


def _miesiac(m: str | None) -> tuple[int, int]:
    d = timezone.localdate()
    try:
        r, mm = (int(x) for x in (m or "").split("-"))
        if 1 <= mm <= 12 and 2000 <= r <= 2100:
            return r, mm
    except ValueError:
        pass
    return d.year, d.month


def miesiac_klucz(m: str | None = None) -> str:
    """Normalizuje ?m=RRRR-MM (błędne → bieżący miesiąc)."""
    r, mm = _miesiac(m)
    return f"{r:04d}-{mm:02d}"


def miesiac_nazwa(m: str) -> str:
    r, mm = _miesiac(m)
    return f"{MIESIACE[mm - 1]} {r}"


def miesiac_przesun(m: str, o: int) -> str:
    r, mm = _miesiac(m)
    i = r * 12 + mm - 1 + o
    return f"{i // 12:04d}-{i % 12 + 1:02d}"


def _transakcje(m: str) -> list[Transakcja]:
    r, mm = _miesiac(m)
    d = lambda dzien: date(r, mm, dzien)  # noqa: E731
    return [
        Transakcja(1, d(10), D("9850.00"), "przychod", "Wynagrodzenie", "praca", "Wynagrodzenie netto"),
        Transakcja(2, d(10), D("2400.00"), "przychod", "Najem", "nieruchomosc", "Czynsz od najemcy"),
        Transakcja(3, d(1), D("1450.00"), "staly", "Mieszkanie", "bank", "Rata kredytu"),
        Transakcja(4, d(5), D("620.00"), "staly", "Mieszkanie", "rzeczy_okresowe", "Czynsz administracyjny"),
        Transakcja(5, d(8), D("89.00"), "staly", "Mieszkanie", "rzeczy_okresowe", "Internet"),
        Transakcja(6, d(3), D("43.99"), "staly", "Subskrypcje", "bank", "Netflix"),
        Transakcja(7, d(3), D("23.99"), "staly", "Subskrypcje", "bank", "Spotify"),
        Transakcja(8, d(2), D("118.40"), "staly", "Elektronika", "vps", "VPS (Azure) — poprzedni miesiąc"),
        Transakcja(9, d(4), D("312.45"), "zmienny", "Jedzenie", "magazyn", "Zakupy spożywcze (lista z magazynu)"),
        Transakcja(10, d(11), D("187.20"), "zmienny", "Jedzenie", "magazyn", "Zakupy spożywcze (lista z magazynu)"),
        Transakcja(11, d(7), D("260.00"), "zmienny", "Transport", "reczne", "Paliwo"),
        Transakcja(12, d(9), D("145.00"), "zmienny", "Rozrywka", "reczne", "Kino i kolacja"),
        Transakcja(13, d(12), D("399.00"), "zmienny", "Elektronika", "elektronika", "Dysk SSD 1 TB"),
        Transakcja(14, d(14), D("96.30"), "zmienny", "Jedzenie", "magazyn", "Chemia i środki czystości"),
        Transakcja(15, d(10), D("1500.00"), "oszczednosc", "Oszczędności", "bank", "Przelew na poduszkę"),
    ]


# TODO(backend): transakcje miesiąca, opcjonalnie po typie, kategorii i źródle (TRANSAKCJA).
def get_transactions(m: str | None = None, typ: str | None = None, kategoria: str | None = None,
                     zrodlo: str | None = None) -> list[Transakcja]:
    lista = _transakcje(miesiac_klucz(m))
    return sorted(
        (t for t in lista if (not typ or t.typ == typ) and (not kategoria or t.kategoria == kategoria)
         and (not zrodlo or t.zrodlo == zrodlo)),
        key=lambda t: t.data, reverse=True,
    )


# TODO(backend): przychody miesiąca (wynagrodzenie z PRACA, najem z NIERUCHOMOŚĆ).
def get_income(m: str | None = None) -> list[Transakcja]:
    return get_transactions(m, typ="przychod")


# TODO(backend): budżet miesięczny per kategoria: plan (BUDZET) + wykonanie (suma TRANSAKCJA).
def get_budget(m: str | None = None) -> list[Budzet]:
    m = miesiac_klucz(m)
    plan = {"Jedzenie": D("1200"), "Mieszkanie": D("2200"), "Transport": D("400"), "Rozrywka": D("300"),
            "Elektronika": D("400"), "Wyjazdy": D("500"), "Subskrypcje": D("100")}
    wyk = {k: D(0) for k in plan}
    for t in _transakcje(m):
        if t.typ in ("staly", "zmienny") and t.kategoria in wyk:
            wyk[t.kategoria] += t.kwota
    return [Budzet(m, k, plan[k], wyk[k]) for k in plan]


# TODO(backend): wydatki stałe (czynsz, kredyt, media, internet) — w tym z RZECZY OKRESOWE.
def get_fixed_expenses(m: str | None = None) -> list[Transakcja]:
    return get_transactions(m, typ="staly")


# TODO(backend): subskrypcje (z RZECZY OKRESOWE / import z banku).
def get_subscriptions() -> list[Subskrypcja]:
    d = timezone.localdate()
    return [
        Subskrypcja(1, "Netflix", D("43.99"), "mies.", d + timedelta(days=16), "Rozrywka"),
        Subskrypcja(2, "Spotify", D("23.99"), "mies.", d + timedelta(days=16), "Rozrywka"),
        Subskrypcja(3, "iCloud 200 GB", D("14.99"), "mies.", d + timedelta(days=5), "Elektronika"),
        Subskrypcja(4, "Domena nocturne.dev", D("79.00"), "rok", d + timedelta(days=120), "Elektronika"),
        Subskrypcja(5, "Claude Pro", D("90.00"), "mies.", d + timedelta(days=9), "Praca"),
    ]


# TODO(backend): koszt VPS (Azure Cost Management, odczyt przez worker) + budżet i alert.
def get_vps_cost(m: str | None = None) -> KosztVPS:
    return KosztVPS(miesiac_klucz(m), D("84.20"), D("131.50"), D("120.00"),
                    [("Maszyna wirtualna B2s", D("58.10")), ("Dysk zarządzany", D("12.40")),
                     ("Publiczny adres IP", D("9.60")), ("Ruch wychodzący", D("4.10"))])


# TODO(backend): historia kosztu VPS (ostatnie miesiące) do wykresu.
def get_vps_history(m: str | None = None) -> list[tuple[str, Decimal]]:
    m = miesiac_klucz(m)
    kwoty = [D("96.10"), D("102.30"), D("99.80"), D("110.20"), D("118.40"), D("131.50")]
    return [(miesiac_przesun(m, i - 5), k) for i, k in enumerate(kwoty)]


# TODO(backend): wydatki zmienne miesiąca (jedzenie, transport, rozrywka, elektronika, wyjazdy).
def get_variable_expenses(m: str | None = None) -> list[Transakcja]:
    return get_transactions(m, typ="zmienny")


# TODO(backend): zakupy z MAGAZYN (lista zakupów → wydatek).
def get_store_purchases(m: str | None = None) -> list[Transakcja]:
    return get_transactions(m, zrodlo="magazyn")


# TODO(backend): cele oszczędnościowe.
def get_savings_goals() -> list[CelOszczednosciowy]:
    d = timezone.localdate()
    return [
        CelOszczednosciowy(1, "Poduszka finansowa (6 mies.)", D("36000"), D("21500"), None, D("1500")),
        CelOszczednosciowy(2, "Wyjazd: Japonia", D("14000"), D("5200"), d + timedelta(days=270), D("900")),
        CelOszczednosciowy(3, "Nowy laptop", D("7000"), D("6100"), d + timedelta(days=60), D("450")),
    ]


def _suma(lista) -> Decimal:
    return sum((t.kwota for t in lista), D(0))


# TODO(backend): podsumowanie miesiąca: przychody, wydatki, oszczędności, plan vs wykonanie.
def get_month_summary(m: str | None = None) -> dict:
    m = miesiac_klucz(m)
    tr = _transakcje(m)
    przychody = _suma(t for t in tr if t.typ == "przychod")
    stale = _suma(t for t in tr if t.typ == "staly")
    zmienne = _suma(t for t in tr if t.typ == "zmienny")
    oszcz = _suma(t for t in tr if t.typ == "oszczednosc")
    budzet = get_budget(m)
    return {
        "miesiac": m,
        "przychody": przychody,
        "stale": stale,
        "zmienne": zmienne,
        "wydatki": stale + zmienne,
        "oszczednosci": oszcz,
        "saldo": przychody - stale - zmienne - oszcz,
        "plan": _suma_plan(budzet),
        "wykonanie": sum((b.wykonanie for b in budzet), D(0)),
        "budzet": budzet,
    }


def _suma_plan(budzet: list[Budzet]) -> Decimal:
    return sum((b.plan for b in budzet), D(0))


# TODO(backend): podsumowanie roku: miesiące (przychody/wydatki), kategorie, koszty z RZECZY OKRESOWE.
def get_year_summary(rok: int | None = None) -> dict:
    rok = rok or timezone.localdate().year
    przych = [D("12250"), D("12250"), D("12250"), D("12250"), D("13100"), D("12250"),
              D("12250"), D("12250"), D("12250"), D("12850"), D("12250"), D("15400")]
    wyd = [D("4820"), D("4310"), D("5120"), D("4600"), D("6900"), D("4700"),
           D("7350"), D("5010"), D("4480"), D("4950"), D("5230"), D("6120")]
    miesiace = [{"nazwa": MIESIACE[i], "klucz": f"{rok}-{i + 1:02d}", "przychody": przych[i], "wydatki": wyd[i],
                 "saldo": przych[i] - wyd[i]} for i in range(12)]
    okresowe = [
        ("Ubezpieczenie mieszkania", D("540.00")), ("OC/AC samochodu", D("1890.00")),
        ("Przegląd samochodu", D("260.00")), ("Podatek od nieruchomości", D("312.00")),
        ("Domena i hosting", D("79.00")), ("Przegląd kotła gazowego", D("250.00")),
    ]
    kategorie = [("Mieszkanie", D("26400")), ("Jedzenie", D("13900")), ("Transport", D("5100")),
                 ("Wyjazdy", D("6200")), ("Elektronika", D("4300")), ("Rozrywka", D("3100")), ("Subskrypcje", D("1180"))]
    return {
        "rok": rok,
        "miesiace": miesiace,
        "przychody": sum(przych, D(0)),
        "wydatki": sum(wyd, D(0)),
        "saldo": sum(przych, D(0)) - sum(wyd, D(0)),
        "max_miesiac": max(max(przych), max(wyd)),
        "okresowe": okresowe,
        "okresowe_suma": sum((k for _, k in okresowe), D(0)),
        "kategorie": kategorie,
        "max_kategoria": max(k for _, k in kategorie),
    }


def get_categories() -> list[str]:
    # TODO(backend): kategorie finansowe — wspolne.mock.get_categories("finanse").
    return [k.nazwa for k in wspolne_mock.get_categories("finanse")]
