"""Dane przykładowe modułu biblioteka.

Encja (docs/ekrany_modulow.md, „baza danych”): POZYCJA (typ, id z TMDB / IGDB / ISBN, status, postęp, ocena).
Dane z TMDB / IGDB / Steam uzupełnia backend (agent Biblioteka) — tu tylko pola na identyfikatory.

Każda funkcja publiczna = jedno miejsce do zastąpienia przez backend (BACKEND_TODO.md).
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

TYPY = {"ksiazka": "Książka", "komiks": "Komiks", "film": "Film", "serial": "Serial", "gra": "Gra"}
KATEGORIE = {"ksiazki": ("ksiazka", "komiks"), "filmy": ("film", "serial"), "gry": ("gra",)}
STATUSY = {"chce": "chcę", "w_trakcie": "w trakcie", "ukonczone": "ukończone", "porzucone": "porzucone"}
PRIORYTETY = {1: "wysoki", 2: "średni", 3: "niski"}


@dataclass
class Pozycja:
    id: int
    typ: str  # klucz z TYPY
    tytul: str
    tworca: str  # autor / reżyser / studio
    rok: int
    gatunki: list[str]
    status: str = "chce"
    priorytet: int = 2
    kto_polecil: str = ""
    ocena: int | None = None  # 1–10
    zewnetrzne_id: str = ""  # ISBN / TMDB / IGDB / Steam app id
    # książki
    seria: str = ""
    strony: int | None = None
    strona: int | None = None
    # filmy i seriale
    dlugosc_min: int | None = None  # film: całość; serial: odcinek
    sezony: int | None = None
    sezon: int | None = None
    odcinek: int | None = None
    odcinki_w_sezonie: int | None = None
    nowe_odcinki: int = 0
    zakonczony: bool | None = None
    obsada: list[str] = field(default_factory=list)
    gdzie_obejrzec: list[str] = field(default_factory=list)
    # gry
    platformy: list[str] = field(default_factory=list)
    gdzie_posiadam: str = ""
    dlc: list[str] = field(default_factory=list)
    tryby: list[str] = field(default_factory=list)  # "single" | "coop" | "multi"
    czas_ukonczenia_h: int | None = None
    godziny: int | None = None
    procent: int | None = None

    @property
    def postep_procent(self) -> int | None:
        if self.typ in ("ksiazka", "komiks") and self.strony and self.strona is not None:
            return round(100 * self.strona / self.strony)
        if self.typ == "serial" and self.sezony and self.sezon:
            return round(100 * (self.sezon - 1) / self.sezony)
        if self.typ == "gra":
            return self.procent
        return None


def _pozycje() -> list[Pozycja]:
    return [
        Pozycja(1, "ksiazka", "Diuna", "Frank Herbert", 1965, ["sci-fi"], "w_trakcie", 1, "Anna K.", None,
                "9788382101543", seria="Kroniki Diuny", strony=704, strona=312),
        Pozycja(2, "ksiazka", "Projekt Hail Mary", "Andy Weir", 2021, ["sci-fi"], "ukonczone", 2, "", 9,
                "9788381883082", strony=496, strona=496),
        Pozycja(3, "ksiazka", "Wiedźmin: Ostatnie życzenie", "Andrzej Sapkowski", 1993, ["fantasy"], "chce", 2, "",
                None, "9788375780635", seria="Wiedźmin", strony=332),
        Pozycja(4, "komiks", "Sandman, tom 1", "Neil Gaiman", 1989, ["fantasy", "horror"], "chce", 3, "Piotr N.",
                None, "9788328146089", seria="Sandman", strony=240),
        Pozycja(5, "ksiazka", "The Phoenix Project", "Gene Kim", 2013, ["IT", "biznes"], "w_trakcie", 1, "", None,
                "9780988262508", strony=345, strona=120),
        Pozycja(10, "film", "Diuna: Część druga", "Denis Villeneuve", 2024, ["sci-fi", "przygodowy"], "ukonczone", 2,
                "", 9, "tmdb:693134", dlugosc_min=166, obsada=["Timothée Chalamet", "Zendaya"], gdzie_obejrzec=["Max"]),
        Pozycja(11, "film", "Oppenheimer", "Christopher Nolan", 2023, ["dramat", "historyczny"], "chce", 1, "Anna K.",
                None, "tmdb:872585", dlugosc_min=180, obsada=["Cillian Murphy"], gdzie_obejrzec=["Prime Video"]),
        Pozycja(12, "film", "Paddington 2", "Paul King", 2017, ["komedia", "familijny"], "chce", 3, "", None,
                "tmdb:346648", dlugosc_min=103, obsada=["Ben Whishaw", "Hugh Grant"], gdzie_obejrzec=["Netflix"]),
        Pozycja(20, "serial", "Severance", "Dan Erickson", 2022, ["sci-fi", "thriller"], "w_trakcie", 1, "", None,
                "tmdb:95396", dlugosc_min=55, sezony=2, sezon=2, odcinek=4, odcinki_w_sezonie=10, nowe_odcinki=2,
                zakonczony=False, obsada=["Adam Scott"], gdzie_obejrzec=["Apple TV+"]),
        Pozycja(21, "serial", "Dark", "Baran bo Odar", 2017, ["sci-fi", "thriller"], "ukonczone", 2, "Piotr N.", 10,
                "tmdb:70523", dlugosc_min=55, sezony=3, sezon=3, odcinek=8, odcinki_w_sezonie=8, zakonczony=True,
                gdzie_obejrzec=["Netflix"]),
        Pozycja(22, "serial", "The Bear", "Christopher Storer", 2022, ["komedia", "dramat"], "chce", 2, "", None,
                "tmdb:136315", dlugosc_min=30, sezony=4, zakonczony=False, gdzie_obejrzec=["Disney+"]),
        Pozycja(30, "gra", "Baldur's Gate 3", "Larian Studios", 2023, ["RPG"], "w_trakcie", 1, "", None,
                "steam:1086940", platformy=["PC"], gdzie_posiadam="Steam", tryby=["single", "coop"],
                czas_ukonczenia_h=100, godziny=62, procent=55),
        Pozycja(31, "gra", "It Takes Two", "Hazelight", 2021, ["przygodowa", "platformowa"], "chce", 2, "Anna K.", None,
                "igdb:119133", platformy=["PC", "PS5"], gdzie_posiadam="EA App", tryby=["coop"], czas_ukonczenia_h=14),
        Pozycja(32, "gra", "Hades", "Supergiant Games", 2020, ["roguelike", "akcja"], "ukonczone", 2, "", 9,
                "steam:1145360", platformy=["PC", "Switch"], gdzie_posiadam="Steam", tryby=["single"],
                czas_ukonczenia_h=25, godziny=48, procent=100),
        Pozycja(33, "gra", "Cyberpunk 2077", "CD Projekt Red", 2020, ["RPG", "akcja"], "chce", 3, "", None,
                "steam:1091500", platformy=["PC"], gdzie_posiadam="GOG", dlc=["Phantom Liberty"], tryby=["single"],
                czas_ukonczenia_h=60),
    ]


# TODO(backend): pozycje danego typu (lub kilku typów), opcjonalnie po statusie.
def get_items(typy: tuple[str, ...] | None = None, status: str | None = None) -> list[Pozycja]:
    return [p for p in _pozycje() if (not typy or p.typ in typy) and (not status or p.status == status)]


# TODO(backend): jedna pozycja po id.
def get_item(id: int) -> Pozycja | None:
    return next((p for p in _pozycje() if p.id == id), None)


# TODO(backend): pozycje „w trakcie” danej kategorii (ksiazki / filmy / gry).
def get_in_progress(kategoria: str) -> list[Pozycja]:
    return get_items(KATEGORIE.get(kategoria), "w_trakcie")


# TODO(backend): gatunki występujące w kategorii (do filtrów).
def get_genres(kategoria: str | None = None) -> list[str]:
    return sorted({g for p in get_items(KATEGORIE.get(kategoria) if kategoria else None) for g in p.gatunki})


# TODO(backend): platformy gier i serwisy streamingowe (do filtrów).
def get_platforms() -> list[str]:
    return ["PC", "PS5", "Xbox", "Switch"]


def get_streaming_services() -> list[str]:
    # TODO(backend): serwisy „gdzie obejrzeć” (z TMDB watch providers).
    return ["Netflix", "Max", "Prime Video", "Disney+", "Apple TV+"]


# TODO(backend): szukanie książek: autor, gatunek, seria, maks. liczba stron.
def search_books(autor: str = "", gatunek: str = "", seria: str = "", strony_max: int | None = None) -> list[Pozycja]:
    wynik = []
    for p in get_items(KATEGORIE["ksiazki"]):
        if autor and autor.lower() not in p.tworca.lower():
            continue
        if gatunek and gatunek not in p.gatunki:
            continue
        if seria and seria.lower() not in p.seria.lower():
            continue
        if strony_max and (p.strony or 0) > strony_max:
            continue
        wynik.append(p)
    return wynik


# TODO(backend): szukanie filmów/seriali. rodzaj: "film" | "serial" | "oba"; filtry wspólne i osobne.
def search_screen(rodzaj: str = "oba", gatunek: str = "", gdzie: str = "", rok_od: int | None = None,
                  dlugosc_max: int | None = None, obsada: str = "", sezony_max: int | None = None,
                  zakonczony: str = "") -> list[Pozycja]:
    typy = {"film": ("film",), "serial": ("serial",)}.get(rodzaj, ("film", "serial"))
    wynik = []
    for p in get_items(typy):
        if gatunek and gatunek not in p.gatunki:
            continue
        if gdzie and gdzie not in p.gdzie_obejrzec:
            continue
        if p.typ == "film":
            if rok_od and p.rok < rok_od:
                continue
            if dlugosc_max and (p.dlugosc_min or 0) > dlugosc_max:
                continue
            if obsada and not any(obsada.lower() in o.lower() for o in p.obsada):
                continue
        else:
            if sezony_max and (p.sezony or 0) > sezony_max:
                continue
            if zakonczony == "tak" and not p.zakonczony:
                continue
            if zakonczony == "nie" and p.zakonczony:
                continue
        wynik.append(p)
    return wynik


# TODO(backend): szukanie gier: platforma, gatunek, maks. czas ukończenia, tryb.
def search_games(platforma: str = "", gatunek: str = "", czas_max: int | None = None, tryb: str = "") -> list[Pozycja]:
    wynik = []
    for p in get_items(("gra",)):
        if platforma and platforma not in p.platformy:
            continue
        if gatunek and gatunek not in p.gatunki:
            continue
        if czas_max and (p.czas_ukonczenia_h or 0) > czas_max:
            continue
        if tryb and tryb not in p.tryby:
            continue
        wynik.append(p)
    return wynik


# TODO(backend): polecanie — pozycje ukończone z wysoką oceną pasujące do typu i gatunku.
def get_recommendations(dla_kogo: str, kategoria: str = "", gatunek: str = "") -> list[Pozycja]:
    typy = KATEGORIE.get(kategoria) if kategoria else None
    wynik = [p for p in get_items(typy, "ukonczone") if (p.ocena or 0) >= 8 and (not gatunek or gatunek in p.gatunki)]
    return sorted(wynik, key=lambda p: -(p.ocena or 0))


@dataclass
class StatystykiKategorii:
    nazwa: str
    wszystkie: int
    ukonczone: int
    w_trakcie: int
    chce: int
    srednia_ocena: float | None
    top_gatunki: list[tuple[str, int]]
    jednostka: str  # „stron”, „h oglądania”, „h grania”
    ilosc: int


# TODO(backend): statystyki osobno dla każdej kategorii.
def get_stats() -> list[StatystykiKategorii]:
    wynik = []
    for kat, nazwa, jedn in (("ksiazki", "Książki i komiksy", "przeczytanych stron"),
                             ("filmy", "Filmy i seriale", "h obejrzane (szac.)"),
                             ("gry", "Gry", "h grania")):
        poz = get_items(KATEGORIE[kat])
        oceny = [p.ocena for p in poz if p.ocena]
        if kat == "ksiazki":
            ilosc = sum(p.strona or 0 for p in poz)
        elif kat == "filmy":
            ilosc = sum((p.dlugosc_min or 0) * (1 if p.typ == "film" else 8) for p in poz if p.status != "chce") // 60
        else:
            ilosc = sum(p.godziny or 0 for p in poz)
        wynik.append(StatystykiKategorii(
            nazwa, len(poz), sum(p.status == "ukonczone" for p in poz), sum(p.status == "w_trakcie" for p in poz),
            sum(p.status == "chce" for p in poz), round(sum(oceny) / len(oceny), 1) if oceny else None,
            Counter(g for p in poz for g in p.gatunki).most_common(3), jedn, ilosc,
        ))
    return wynik


# ---------------------------------------------------------------------------
# Widok gościa (moduł do przyznania): tylko tytuł, typ, autor/twórca, rok.
# Bez ocen, postępu, notatek, kto polecił i statystyk.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class TytulGoscia:
    typ: str  # klucz TYPY
    tytul: str
    tworca: str
    rok: int


def _dla_goscia(p: Pozycja) -> TytulGoscia:
    return TytulGoscia(p.typ, p.tytul, p.tworca, p.rok)


# TODO(backend): „Co już mam” dla gościa — pozycje o statusie innym niż „chce”, posortowane po tytule.
def get_owned_titles(kategoria: str | None = None) -> list[TytulGoscia]:
    typy = KATEGORIE.get(kategoria) if kategoria else None
    return sorted((_dla_goscia(p) for p in get_items(typy) if p.status != "chce"), key=lambda t: t.tytul)


# TODO(backend): polecanie dla gościa — ukończone z wysoką oceną; ocena służy tylko do wyboru, nie wychodzi.
def get_guest_recommendations(kategoria: str = "", gatunek: str = "") -> list[TytulGoscia]:
    return [_dla_goscia(p) for p in get_recommendations("", kategoria, gatunek)]
