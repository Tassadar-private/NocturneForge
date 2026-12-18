"""Dane przykładowe modułu wycieczki.

Encje z docs/ekrany_modulow.md („baza danych”): WYJAZD, MIEJSCE (place_id, status),
OCENA (wizyta, kryteria, wróciłbym, kontekst). Każda wizyta to osobna ocena (bez nadpisywania).
Każda funkcja publiczna = jedno miejsce do zastąpienia przez backend (BACKEND_TODO.md).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, time, timedelta
from decimal import Decimal

from django.utils import timezone

STATUSY_WYJAZDU = {"pomysl": "pomysł", "planowany": "planowany", "w_trakcie": "w trakcie", "zakonczony": "zakończony"}
STATUSY_MIEJSCA = {"dziala": "działa", "do_sprawdzenia": "do sprawdzenia", "zamkniete": "zamknięte"}
WROCILBYM = {"tak": "tak", "moze": "może", "nie": "nie"}
TYPY_MIEJSC = {"restauracja": "Restauracja", "miejsce": "Miejsce / atrakcja"}
KRYTERIA = {
    "restauracja": [("jedzenie", "Jedzenie"), ("obsluga", "Obsługa"), ("wnetrze", "Wnętrze"),
                    ("cena_jakosc", "Cena do jakości")],
    "miejsce": [("atrakcyjnosc", "Atrakcyjność"), ("tlok", "Tłok (10 = pusto)"), ("dojazd", "Dojazd"),
                ("cena", "Cena"), ("czas", "Ile czasu zajmuje (10 = warte każdej minuty)")],
}
LATA_DO_SPRAWDZENIA = 2  # ocena starsza niż 2–3 lata → „do sprawdzenia”


@dataclass
class Wyjazd:
    id: int
    nazwa: str
    miasto: str
    z_kim: str
    status: str  # klucz STATUSY_WYJAZDU
    od: date | None = None
    do: date | None = None
    budzet: Decimal | None = None
    koszt_faktyczny: Decimal | None = None
    transport: str = ""
    nocleg: str = ""
    notatki: str = ""
    zdjecia: list[str] = field(default_factory=list)


@dataclass
class PunktPlanu:
    dzien: date
    godzina: time
    nazwa: str
    miejsce_id: int | None = None
    notatka: str = ""


@dataclass
class PozycjaPakowania:
    nazwa: str
    kategoria: str
    spakowane: bool = False
    z_magazynu: str = ""  # lokalizacja w MAGAZYNIE


@dataclass
class Miejsce:
    id: int
    nazwa: str
    miasto: str
    typ: str  # "restauracja" | "miejsce"
    place_id: str = ""  # Google Place ID (tylko zapisany tekst, bez integracji)
    status: str = "dziala"
    wzorcowe: bool = False  # miejsce wzorcowe do kalibracji skali


@dataclass
class Ocena:
    id: int
    miejsce_id: int
    wyjazd_id: int | None
    data: date
    ocena: int  # 1–10
    kryteria: dict[str, int]
    wrocilbym: str  # "tak" | "moze" | "nie"
    sezon: str = ""
    z_kim: str = ""
    zamowione: str = ""
    zaplacone: Decimal | None = None
    zdjecie: str = ""
    opis: str = ""


@dataclass
class PozycjaKosztow:
    kategoria: str
    plan: Decimal
    faktycznie: Decimal | None

    @property
    def roznica(self) -> Decimal | None:
        return None if self.faktycznie is None else self.faktycznie - self.plan


@dataclass
class MiejsceZOcena:
    """Wiersz bazy ocen: miejsce + ostatnia ocena + liczba wizyt."""

    miejsce: Miejsce
    ostatnia: Ocena
    wizyt: int
    srednia: Decimal

    @property
    def ocena_stara(self) -> bool:
        return (timezone.localdate() - self.ostatnia.data).days > LATA_DO_SPRAWDZENIA * 365


def _d(dni: int) -> date:
    return timezone.localdate() + timedelta(days=dni)


# TODO(backend): opisy skali 1–10 (każda liczba z opisem), wspólne dla kart oceny.
def get_rating_scale() -> dict[int, str]:
    return {
        1: "Fatalnie, nigdy więcej",
        2: "Bardzo słabo",
        3: "Słabo, wiele braków",
        4: "Poniżej przeciętnej",
        5: "Przeciętnie, nic szczególnego",
        6: "Poprawnie, drobne minusy",
        7: "Dobrze, polecę znajomym",
        8: "Bardzo dobrze, chcę wrócić",
        9: "Wybitnie, punkt obowiązkowy",
        10: "Wzorzec: najlepsze w swojej kategorii",
    }


# TODO(backend): kryteria oceny dla typu („restauracja” | „miejsce”).
def get_criteria(typ: str) -> list[tuple[str, str]]:
    return KRYTERIA.get(typ, [])


# TODO(backend): wyjazdy (WYJAZD), najbliższe pierwsze.
def get_trips() -> list[Wyjazd]:
    return [
        Wyjazd(1, "Kraków na weekend", "Kraków", "Anna", "planowany", _d(11), _d(13), Decimal("1200"), None,
               "PKP IC, bilety kupione", "Hotel Wawel, ul. Przykładowa 3"),
        Wyjazd(2, "Gdańsk latem", "Gdańsk", "sam", "pomysl", notatki="Westerplatte, Oliwa, plaża w Brzeźnie."),
        Wyjazd(3, "Wrocław", "Wrocław", "znajomi", "zakonczony", _d(-60), _d(-57), Decimal("1500"), Decimal("1684.50"),
               "samochód", "Apartament przy Rynku", "Za dużo planu na jeden dzień.", ["rynek.jpg", "panorama.jpg"]),
    ]


# TODO(backend): jeden wyjazd po id (None, gdy brak).
def get_trip(id: int) -> Wyjazd | None:
    return next((w for w in get_trips() if w.id == id), None)


# TODO(backend): plan dnia wyjazdu (atrakcje i godziny), posortowany.
def get_day_plan(wyjazd_id: int) -> list[PunktPlanu]:
    w = get_trip(wyjazd_id)
    if not w or not w.od:
        return []
    return [
        PunktPlanu(w.od, time(17, 30), "Zameldowanie w hotelu"),
        PunktPlanu(w.od, time(19, 0), "Kolacja", 1),
        PunktPlanu(w.od + timedelta(days=1), time(10, 0), "Wawel", 3),
        PunktPlanu(w.od + timedelta(days=1), time(13, 30), "Obiad", 2),
        PunktPlanu(w.od + timedelta(days=1), time(16, 0), "Kazimierz: spacer"),
        PunktPlanu(w.od + timedelta(days=2), time(11, 0), "Muzeum", 4),
    ]


# TODO(backend): lista pakowania z szablonu (RZECZY OKRESOWE: szablony wyjazdów) + lokalizacje z MAGAZYNU.
def get_packing_list(wyjazd_id: int) -> list[PozycjaPakowania]:
    return [
        PozycjaPakowania("Dowód osobisty", "dokumenty", True),
        PozycjaPakowania("Bilety (PDF w telefonie)", "dokumenty", True),
        PozycjaPakowania("Ładowarka + powerbank", "elektronika", False, "Gabinet › Regał › Półka 2"),
        PozycjaPakowania("Kosmetyczka", "higiena", False, "Łazienka"),
        PozycjaPakowania("Kurtka przeciwdeszczowa", "ubrania", False, "Przedpokój › Szafa wnękowa"),
        PozycjaPakowania("Wygodne buty", "ubrania", True),
    ]


# TODO(backend): koszty wyjazdu: plan vs faktycznie (rozliczenie → FINANSE, TRANSAKCJA).
def get_trip_costs(wyjazd_id: int) -> list[PozycjaKosztow]:
    faktyczne = wyjazd_id == 3
    return [
        PozycjaKosztow("Transport", Decimal("300"), Decimal("342.50") if faktyczne else None),
        PozycjaKosztow("Nocleg", Decimal("600"), Decimal("640") if faktyczne else None),
        PozycjaKosztow("Jedzenie", Decimal("400"), Decimal("512") if faktyczne else None),
        PozycjaKosztow("Atrakcje", Decimal("200"), Decimal("190") if faktyczne else None),
    ]


def _miejsca() -> list[Miejsce]:
    return [
        Miejsce(1, "Bistro pod Arkadami", "Kraków", "restauracja", "ChIJ-przyklad-1"),
        Miejsce(2, "Pierogarnia Babci", "Kraków", "restauracja", "ChIJ-przyklad-2", wzorcowe=True),
        Miejsce(3, "Wawel", "Kraków", "miejsce", "ChIJ-przyklad-3", wzorcowe=True),
        Miejsce(4, "Muzeum Inżynierii", "Kraków", "miejsce", "ChIJ-przyklad-4"),
        Miejsce(5, "Kawiarnia Literacka", "Wrocław", "restauracja", "ChIJ-przyklad-5"),
        Miejsce(6, "Hala Stulecia", "Wrocław", "miejsce", "ChIJ-przyklad-6"),
        Miejsce(7, "Bar Mleczny Słonecznik", "Gdańsk", "restauracja", "ChIJ-przyklad-7", "zamkniete"),
    ]


def _oceny() -> list[Ocena]:
    return [
        Ocena(1, 1, None, _d(-1200), 7, {"jedzenie": 8, "obsluga": 6, "wnetrze": 7, "cena_jakosc": 7}, "tak",
              "jesień", "Anna", "Żurek, pierogi", Decimal("96"), opis="Dobre, ale głośno."),
        Ocena(2, 2, None, _d(-400), 9, {"jedzenie": 9, "obsluga": 8, "wnetrze": 7, "cena_jakosc": 10}, "tak",
              "zima", "sam", "Pierogi ruskie", Decimal("38")),
        Ocena(3, 2, None, _d(-30), 8, {"jedzenie": 8, "obsluga": 8, "wnetrze": 7, "cena_jakosc": 9}, "tak",
              "zima", "Anna", "Pierogi z mięsem", Decimal("44")),
        Ocena(4, 3, None, _d(-900), 9, {"atrakcyjnosc": 10, "tlok": 5, "dojazd": 9, "cena": 8, "czas": 9}, "moze",
              "lato", "rodzina", "", Decimal("80")),
        Ocena(5, 4, None, _d(-300), 6, {"atrakcyjnosc": 6, "tlok": 8, "dojazd": 7, "cena": 7, "czas": 5}, "nie",
              "wiosna", "sam", "", Decimal("25")),
        Ocena(6, 5, 3, _d(-59), 8, {"jedzenie": 7, "obsluga": 9, "wnetrze": 9, "cena_jakosc": 7}, "tak",
              "jesień", "znajomi", "Kawa, sernik", Decimal("52")),
        Ocena(7, 6, 3, _d(-58), 7, {"atrakcyjnosc": 8, "tlok": 6, "dojazd": 7, "cena": 7, "czas": 7}, "moze",
              "jesień", "znajomi", "", Decimal("30")),
        Ocena(8, 7, None, _d(-1500), 6, {"jedzenie": 6, "obsluga": 5, "wnetrze": 4, "cena_jakosc": 9}, "moze",
              "lato", "sam", "Naleśniki", Decimal("22")),
    ]


# TODO(backend): jedno miejsce (MIEJSCE) po id.
def get_place(id: int) -> Miejsce | None:
    return next((m for m in _miejsca() if m.id == id), None)


# TODO(backend): wszystkie miejsca (do wyboru w karcie oceny), opcjonalnie danego typu.
def get_places(typ: str | None = None) -> list[Miejsce]:
    return [m for m in _miejsca() if typ is None or m.typ == typ]


# TODO(backend): oceny jednego miejsca (każda wizyta osobno), najnowsze pierwsze.
def get_ratings(miejsce_id: int) -> list[Ocena]:
    return sorted((o for o in _oceny() if o.miejsce_id == miejsce_id), key=lambda o: o.data, reverse=True)


# TODO(backend): baza ocen z filtrem: miasto, minimalna ocena, wróciłbym, oceny od daty.
def search_rated_places(miasto: str = "", min_ocena: int | None = None, wrocilbym: str = "",
                        ocena_od: date | None = None, typ: str = "") -> list[MiejsceZOcena]:
    wynik = []
    for m in _miejsca():
        oceny = get_ratings(m.id)
        if not oceny:
            continue
        ost = oceny[0]
        if miasto and miasto.lower() not in m.miasto.lower():
            continue
        if typ and m.typ != typ:
            continue
        if min_ocena and ost.ocena < min_ocena:
            continue
        if wrocilbym and ost.wrocilbym != wrocilbym:
            continue
        if ocena_od and ost.data < ocena_od:
            continue
        srednia = Decimal(sum(o.ocena for o in oceny)) / len(oceny)
        wynik.append(MiejsceZOcena(m, ost, len(oceny), srednia.quantize(Decimal("0.1"))))
    return sorted(wynik, key=lambda r: (-r.ostatnia.ocena, r.miejsce.nazwa))


# TODO(backend): miasta z bazy ocen (do filtra).
def get_cities() -> list[str]:
    return sorted({m.miasto for m in _miejsca()})


# TODO(backend): miejsca wzorcowe do corocznej kalibracji z ocenami w kolejnych latach.
def get_calibration() -> list[tuple[Miejsce, list[Ocena]]]:
    return [(m, get_ratings(m.id)) for m in _miejsca() if m.wzorcowe]
