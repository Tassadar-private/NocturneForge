"""Dane przykładowe modułu trening.

Encje z docs/ekrany_modulow.md („baza danych”): TRENING_LOG, POMIAR.
Dodatkowo cel, plan tygodnia i regeneracja (ekrany diagramu TRENING).
Każda funkcja publiczna = jedno miejsce do zastąpienia przez backend (BACKEND_TODO.md).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from django.utils import timezone

TYPY = {"sila": "Siła", "cardio": "Cardio", "mobilnosc": "Mobilność", "wolne": "Dzień wolny"}
DNI = ["poniedziałek", "wtorek", "środa", "czwartek", "piątek", "sobota", "niedziela"]


@dataclass
class Cel:
    typ: str  # "sila" | "kondycja" | "sylwetka"
    opis: str
    termin: date
    treningi_w_tygodniu: int
    # Cele makro przekazywane do JEDZENIA (suwaki).
    kcal: int
    bialko_g: int
    tluszcz_g: int
    wegle_g: int


@dataclass
class Cwiczenie:
    nazwa: str
    serie: int
    powtorzenia: int | None = None
    ciezar_kg: Decimal | None = None
    czas_min: int | None = None


@dataclass
class DzienPlanu:
    dzien: int  # 0 = poniedziałek
    typ: str  # klucz z TYPY
    nazwa: str
    cwiczenia: list[Cwiczenie] = field(default_factory=list)
    godzina: str = "07:00"

    @property
    def nazwa_dnia(self) -> str:
        return DNI[self.dzien]


@dataclass
class TreningLog:
    id: int
    data: date
    typ: str
    czas_min: int
    cwiczenia: list[Cwiczenie]
    samopoczucie: int  # 1–5
    notatka: str = ""


@dataclass
class Pomiar:
    data: date
    waga_kg: Decimal
    obwod_pasa_cm: Decimal
    tetno_spoczynkowe: int
    przysiad_1rm_kg: Decimal
    bieg_5km_min: Decimal


@dataclass
class Regeneracja:
    data: date
    sen_h: Decimal
    jakosc_snu: int  # 1–5
    dzien_wolny: bool
    zakwasy: int  # 0–3


@dataclass
class Postep:
    nazwa: str
    start: Decimal
    teraz: Decimal
    cel: Decimal
    jednostka: str
    wiecej_lepiej: bool = True

    @property
    def procent(self) -> int:
        zakres = self.cel - self.start
        if zakres == 0:
            return 100
        return max(0, min(100, int((self.teraz - self.start) / zakres * 100)))

    @property
    def ok(self) -> bool:
        """Postęp OK = co najmniej 40% drogi do celu (prosta reguła przykładowa)."""
        return self.procent >= 40


def _d(dni: int) -> date:
    return timezone.localdate() - timedelta(days=dni)


# TODO(backend): bieżący cel treningowy (z celami makro dla JEDZENIA).
def get_goal() -> Cel:
    return Cel("sila", "Przysiad 100 kg i bieg 5 km poniżej 27 min", timezone.localdate() + timedelta(days=120), 4,
               2600, 160, 80, 290)


# TODO(backend): plan tygodnia (7 dni, poniedziałek = 0).
def get_week_plan() -> list[DzienPlanu]:
    return [
        DzienPlanu(0, "sila", "Dół ciała", [Cwiczenie("Przysiad", 5, 5, Decimal("80")),
                                            Cwiczenie("Martwy ciąg rumuński", 3, 8, Decimal("60"))]),
        DzienPlanu(1, "cardio", "Bieg spokojny", [Cwiczenie("Bieg", 1, czas_min=35)], "18:00"),
        DzienPlanu(2, "sila", "Góra ciała", [Cwiczenie("Wyciskanie leżąc", 5, 5, Decimal("62.5")),
                                             Cwiczenie("Wiosłowanie", 4, 8, Decimal("50"))]),
        DzienPlanu(3, "mobilnosc", "Mobilność bioder i barków", [Cwiczenie("Rozciąganie", 1, czas_min=20)], "20:00"),
        DzienPlanu(4, "sila", "Całe ciało", [Cwiczenie("Przysiad przedni", 4, 6, Decimal("55")),
                                             Cwiczenie("Podciąganie", 4, 6)]),
        DzienPlanu(5, "cardio", "Interwały", [Cwiczenie("Bieg interwałowy 6×400 m", 6, czas_min=30)], "10:00"),
        DzienPlanu(6, "wolne", "Regeneracja", []),
    ]


# TODO(backend): log treningów (TRENING_LOG), najnowsze pierwsze, opcjonalnie filtr po typie.
def get_logs(typ: str | None = None, limit: int = 20) -> list[TreningLog]:
    logi = [
        TreningLog(6, _d(1), "sila", 60, [Cwiczenie("Przysiad", 5, 5, Decimal("80")),
                                          Cwiczenie("Martwy ciąg rumuński", 3, 8, Decimal("60"))], 4),
        TreningLog(5, _d(3), "cardio", 34, [Cwiczenie("Bieg 6 km", 1, czas_min=34)], 3, "Ciężkie nogi."),
        TreningLog(4, _d(4), "sila", 55, [Cwiczenie("Wyciskanie leżąc", 5, 5, Decimal("60")),
                                          Cwiczenie("Wiosłowanie", 4, 8, Decimal("50"))], 4),
        TreningLog(3, _d(6), "mobilnosc", 20, [Cwiczenie("Rozciąganie", 1, czas_min=20)], 5),
        TreningLog(2, _d(8), "sila", 62, [Cwiczenie("Przysiad", 5, 5, Decimal("77.5"))], 3),
        TreningLog(1, _d(10), "cardio", 30, [Cwiczenie("Interwały 6×400 m", 6, czas_min=30)], 4),
    ]
    if typ:
        logi = [l for l in logi if l.typ == typ]
    return logi[:limit]


# TODO(backend): jeden wpis logu po id (None, gdy brak).
def get_log(id: int) -> TreningLog | None:
    return next((l for l in get_logs() if l.id == id), None)


# TODO(backend): pomiary (POMIAR), od najstarszego.
def get_measurements() -> list[Pomiar]:
    return [
        Pomiar(_d(84), Decimal("84.0"), Decimal("92"), 66, Decimal("70"), Decimal("31.5")),
        Pomiar(_d(56), Decimal("83.1"), Decimal("90"), 64, Decimal("75"), Decimal("30.2")),
        Pomiar(_d(28), Decimal("82.4"), Decimal("89"), 62, Decimal("77.5"), Decimal("29.4")),
        Pomiar(_d(2), Decimal("82.0"), Decimal("88"), 61, Decimal("80"), Decimal("29.0")),
    ]


# TODO(backend): postęp względem celu (Postęp OK?), liczony z pomiarów.
def get_progress() -> list[Postep]:
    p = get_measurements()
    return [
        Postep("Przysiad 1RM", p[0].przysiad_1rm_kg, p[-1].przysiad_1rm_kg, Decimal("100"), "kg"),
        Postep("Bieg 5 km", p[0].bieg_5km_min, p[-1].bieg_5km_min, Decimal("27"), "min", wiecej_lepiej=False),
        Postep("Obwód pasa", p[0].obwod_pasa_cm, p[-1].obwod_pasa_cm, Decimal("84"), "cm", wiecej_lepiej=False),
        Postep("Tętno spoczynkowe", Decimal(p[0].tetno_spoczynkowe), Decimal(p[-1].tetno_spoczynkowe), Decimal("58"),
               "ud./min", wiecej_lepiej=False),
    ]


# TODO(backend): ocena „Postęp OK?” (tak → plan bez zmian, nie → zmień plan).
def assess_progress() -> tuple[bool, list[str]]:
    slabe = [p.nazwa for p in get_progress() if not p.ok]
    return (not slabe, slabe)


# TODO(backend): regeneracja z ostatnich dni (sen, dni wolne).
def get_recovery(dni: int = 7) -> list[Regeneracja]:
    return [
        Regeneracja(_d(i), Decimal(str(6.5 + (i % 3) * 0.5)), 3 + (i % 3) // 2, i in (0, 6), (i * 2) % 4)
        for i in range(dni)
    ]
