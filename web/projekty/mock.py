"""Dane przykładowe modułu projekty.

Encja z docs/ekrany_modulow.md („baza danych”): PARTIA_KOMBUCZY (daty, pomiary pH).
Każda funkcja publiczna = jedno miejsce do zastąpienia przez backend (BACKEND_TODO.md).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from django.utils import timezone


@dataclass
class Projekt:
    slug: str
    nazwa: str
    opis: str
    status: str  # "aktywny" | "planowany" | "wstrzymany"
    link_app: str = ""  # nazwa url (np. "projekty:kombucza") albo pusta


@dataclass
class PomiarKombuczy:
    data: date
    dzien: int  # dzień fermentacji
    ph: Decimal
    temp_c: Decimal
    zapach: str  # "octowy" | "neutralny" | "dziwny"
    wyglad: str  # "nowy_scoby" | "osad" | "plesn"
    smak: str  # "za_slodka" | "ok" | "za_kwasna" | ""
    plesn: bool = False


@dataclass
class PartiaKombuczy:
    id: int
    numer: str
    data_nastawienia: date
    herbata: str
    cukier_g: int
    objetosc_l: Decimal
    ph_startowe: Decimal
    status: str  # "fermentacja" | "druga_fermentacja" | "lodowka" | "zakonczona" | "wylana"
    data_rozlania: date | None = None
    data_lodowki: date | None = None
    liczba_butelek: int | None = None
    dodatki: str = ""
    pomiary: list[PomiarKombuczy] = field(default_factory=list)
    notatka: str = ""

    @property
    def dzien(self) -> int:
        return (timezone.localdate() - self.data_nastawienia).days


@dataclass
class PozycjaSprawdzenia:
    nazwa: str
    rodzaj: str  # "skladnik" | "sprzet"
    jest: bool
    stan: str = ""  # opis stanu z MAGAZYNU, np. "2 opak."


@dataclass
class Decyzja:
    krok: str  # slug kroku cyklu
    tytul: str
    opis: str
    poziom: str  # "ok" | "uwaga" | "blad"


STATUSY_PARTII = {
    "fermentacja": "fermentacja",
    "druga_fermentacja": "druga fermentacja",
    "lodowka": "w lodówce",
    "zakonczona": "zakończona",
    "wylana": "wylana",
}

# Kroki cyklu (slug, nazwa) w kolejności z diagramu.
KROKI = [
    ("sprawdzenie", "Sprawdzenie składników i sprzętu"),
    ("mycie", "Mycie i wyparzanie"),
    ("nastawienie", "Nastawienie (dzień 0)"),
    ("kontrola", "Kontrola od dnia 7"),
    ("rozlanie", "Rozlanie"),
    ("druga-fermentacja", "Druga fermentacja"),
    ("lodowka", "Lodówka"),
    ("scoby", "Odłóż SCOBY"),
]
KROKI_DODATKOWE = [
    ("dokup", "Dokup brakujące"),
    ("wylej", "Wylej płyn i SCOBY"),
    ("fermentuj-dalej", "Fermentuj dalej"),
    ("za-kwasna", "Za kwaśna"),
]


def _d(dni: int) -> date:
    return timezone.localdate() - timedelta(days=dni)


# TODO(backend): lista projektów.
def get_projects() -> list[Projekt]:
    return [
        Projekt("kombucza", "Kombucza", "Cykl ok. 1–2 tygodni, powtarzalny. Dziennik partii i pomiary pH.", "aktywny",
                "projekty:kombucza"),
        Projekt("stacja-pogodowa", "Stacja pogodowa (DIY)", "ESP32 + czujniki; szczegóły sprzętu w Elektronice.",
                "planowany", "elektronika:index"),
        Projekt("ogrod-balkon", "Zioła na balkonie", "Bazylia, mięta, tymianek. Podlewanie w Rzeczach okresowych.",
                "wstrzymany", "rzeczy_okresowe:index"),
    ]


# TODO(backend): partie kombuczy (PARTIA_KOMBUCZY), najnowsze pierwsze.
def get_batches() -> list[PartiaKombuczy]:
    p3 = PartiaKombuczy(3, "K-2026-03", _d(9), "czarna cejlońska", 80, Decimal("1.0"), Decimal("3.8"), "fermentacja",
                        pomiary=[
                            PomiarKombuczy(_d(2), 7, Decimal("3.6"), Decimal("22.5"), "octowy", "nowy_scoby", "za_slodka"),
                            PomiarKombuczy(_d(0), 9, Decimal("3.2"), Decimal("23.0"), "octowy", "nowy_scoby", ""),
                        ])
    p2 = PartiaKombuczy(2, "K-2026-02", _d(30), "zielona sencha", 70, Decimal("1.0"), Decimal("3.9"), "lodowka",
                        _d(20), _d(18), 3, "imbir, cytryna", [
                            PomiarKombuczy(_d(23), 7, Decimal("3.4"), Decimal("21.0"), "octowy", "nowy_scoby", "za_slodka"),
                            PomiarKombuczy(_d(21), 9, Decimal("3.0"), Decimal("21.5"), "octowy", "nowy_scoby", "ok"),
                        ], "Dobra, lekko musująca.")
    p1 = PartiaKombuczy(1, "K-2026-01", _d(52), "czarna assam", 80, Decimal("1.0"), Decimal("4.0"), "wylana",
                        pomiary=[
                            PomiarKombuczy(_d(45), 7, Decimal("4.1"), Decimal("18.0"), "dziwny", "plesn", "", True),
                        ], notatka="Pleśń przy zbyt niskiej temperaturze. Wylane, słoik wyparzony.")
    return [p3, p2, p1]


# TODO(backend): jedna partia po id (None, gdy brak).
def get_batch(id: int) -> PartiaKombuczy | None:
    return next((p for p in get_batches() if p.id == id), None)


# TODO(backend): bieżąca (aktywna) partia albo None.
def get_current_batch() -> PartiaKombuczy | None:
    return next((p for p in get_batches() if p.status in ("fermentacja", "druga_fermentacja")), None)


# TODO(backend): stan składników i sprzętu (część z MAGAZYNU: partie i lokalizacje).
def get_checklist() -> list[PozycjaSprawdzenia]:
    return [
        PozycjaSprawdzenia("Herbata (czarna lub zielona)", "skladnik", True, "2 opak. w spiżarni"),
        PozycjaSprawdzenia("Cukier", "skladnik", True, "1,5 kg"),
        PozycjaSprawdzenia("SCOBY", "skladnik", True, "hotel SCOBY w lodówce"),
        PozycjaSprawdzenia("Płyn startowy (pH ≤ 4,0)", "skladnik", True, "0,3 l z partii K-2026-02"),
        PozycjaSprawdzenia("Szklany słoik 2 l", "sprzet", True),
        PozycjaSprawdzenia("Gaza i gumka", "sprzet", True),
        PozycjaSprawdzenia("pH-metr / paski", "sprzet", False, "paski się skończyły"),
        PozycjaSprawdzenia("Butelki na ciśnienie", "sprzet", True, "6 szt."),
    ]


# TODO(backend): logika decyzji po pomiarze (diagram: Pleśń? → pH 2,5–4,2? → Smak OK?).
def next_step_for_measurement(ph: Decimal | None, plesn: bool, zapach: str = "", smak: str = "") -> Decyzja:
    if plesn or zapach == "dziwny":
        return Decyzja("wylej", "Wylej płyn i SCOBY",
                       "Pleśń lub dziwny zapach: wylej całość, wyparz słoik i zacznij od nowa.", "blad")
    if ph is None:
        return Decyzja("kontrola", "Podaj pH", "Bez pomiaru pH nie da się ocenić partii.", "uwaga")
    if ph > Decimal("4.2"):
        return Decyzja("fermentuj-dalej", "Fermentuj dalej",
                       "pH powyżej 4,2: fermentacja trwa. Kolejny pomiar za 1–2 dni.", "uwaga")
    if ph < Decimal("2.5"):
        return Decyzja("za-kwasna", "Za kwaśna",
                       "pH poniżej 2,5: rozcieńcz świeżą herbatą i rozlej.", "uwaga")
    if smak == "za_slodka":
        return Decyzja("fermentuj-dalej", "Fermentuj dalej",
                       "pH w normie, ale za słodka: poczekaj 1–2 dni i zmierz ponownie.", "uwaga")
    if smak == "ok":
        return Decyzja("rozlanie", "Rozlanie",
                       "pH 2,5–4,2 i smak OK: rozlej do butelek (zostaw ok. 2,5 cm wolnego miejsca).", "ok")
    return Decyzja("kontrola", "Spróbuj smaku",
                   "pH w normie (2,5–4,2). Oceń smak, żeby zdecydować o rozlaniu.", "ok")
