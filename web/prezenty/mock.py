"""Dane przykładowe panelu prezentowego.

Zasada prywatności: funkcje dla właściciela (get_gift_ideas_owner, get_gift_idea_owner) NIGDY
nie zwracają rezerwacji ani flagi rezerwacji. Goście dostają osobną, okrojoną dataclass
PomyslGoscia (zarezerwowany: bool, bez nicku). Nick z rezerwacji nie trafia do żadnego widoku.

Źródła automatyczne: Elektronika → Do kupienia (flaga moze_byc_prezentem) i Biblioteka (status „chce”).
Właściciel może je ukryć.

Każda funkcja publiczna = jedno miejsce do zastąpienia przez backend (BACKEND_TODO.md).
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal

from django.utils import timezone

ZRODLA = {"wlasny": "własny", "elektronika": "Elektronika", "biblioteka": "Biblioteka"}
PRIORYTETY = {1: "wysoki", 2: "średni", 3: "niski"}
STATUSY = {"aktywna": "aktywna", "ukryta": "ukryta", "otrzymana": "otrzymana"}
KATEGORIE = ["Książki", "Gry", "Filmy", "Elektronika", "Kuchnia", "Ubrania", "Hobby", "Doświadczenia", "Inne"]

# Przesunięcia id pozycji automatycznych (jedna przestrzeń id na liście prezentów).
ID_ELEKTRONIKA = 1000
ID_BIBLIOTEKA = 2000


@dataclass
class PomyslNaPrezent:
    """Pozycja listy życzeń (widok właściciela). Bez żadnych danych o rezerwacjach."""

    id: int
    nazwa: str
    kategoria: str
    cena_od: Decimal | None
    cena_do: Decimal | None
    priorytet: int  # klucz PRIORYTETY (1 = wysoki)
    link: str = ""
    notatka: str = ""  # wskazówka dla kupujących (widzą ją goście)
    zrodlo: str = "wlasny"  # klucz ZRODLA
    zrodlo_id: int | None = None  # id w module źródłowym
    ukryty: bool = False
    otrzymany: bool = False

    @property
    def status(self) -> str:
        if self.otrzymany:
            return "otrzymana"
        if self.ukryty:
            return "ukryta"
        return "aktywna"

    @property
    def automatyczna(self) -> bool:
        return self.zrodlo != "wlasny"


@dataclass
class PomyslGoscia:
    """Okrojona pozycja dla gościa. zarezerwowany: True/False, None = podgląd właściciela (bez informacji)."""

    id: int
    nazwa: str
    kategoria: str
    cena_od: Decimal | None
    cena_do: Decimal | None
    priorytet: int
    link: str = ""
    notatka: str = ""
    zarezerwowany: bool | None = None


@dataclass
class Rezerwacja:
    id: int
    pomysl_id: int
    nick: str = ""  # opcjonalny; nie pokazujemy go nikomu
    kiedy: datetime | None = None


@dataclass
class Okazja:
    nazwa: str
    data: date

    @property
    def za_dni(self) -> int:
        return (self.data - timezone.localdate()).days


@dataclass
class Preferencje:
    rozmiary: dict[str, str] = field(default_factory=dict)
    ulubione_kolory: list[str] = field(default_factory=list)
    ulubione_marki: list[str] = field(default_factory=list)
    czego_nie_kupowac: list[str] = field(default_factory=list)


@dataclass
class LinkDlaGosci:
    id: int
    etykieta: str
    utworzono: date
    waznosc_dni: int

    @property
    def wazny_do(self) -> date:
        return self.utworzono + timedelta(days=self.waznosc_dni)


@dataclass
class UstawieniaZrodel:
    elektronika: bool = True
    biblioteka: bool = True
    kategorie_magazynu: list[str] = field(default_factory=list)  # do „Tego już mam”


@dataclass
class JuzMam:
    """„Tego już mam”: same tytuły i nazwy (bez lokalizacji, ilości, ocen)."""

    biblioteka: list[str]
    magazyn: list[str]


@dataclass
class PomyslOgolny:
    nazwa: str
    opis: str
    cena_od: Decimal | None = None
    cena_do: Decimal | None = None


# ------------------------------------------------------------------ dane wewnętrzne

def _dzis() -> date:
    return timezone.localdate()


def _wlasne() -> list[PomyslNaPrezent]:
    D = Decimal
    return [
        PomyslNaPrezent(1, "Młynek do kawy ręczny", "Kuchnia", D("150"), D("300"), 1,
                        "https://example.com/mlynek", "Stalowe żarna, regulacja grubości."),
        PomyslNaPrezent(2, "Bluza z kapturem, ciemna zieleń", "Ubrania", D("120"), D("250"), 2,
                        "", "Rozmiar L, bez nadruków."),
        PomyslNaPrezent(3, "Zestaw do kaligrafii", "Hobby", D("80"), D("160"), 2,
                        "https://example.com/kaligrafia", "Stalówki + tusz, dla początkujących."),
        PomyslNaPrezent(4, "Bilet na koncert muzyki filmowej", "Doświadczenia", D("150"), D("400"), 1,
                        "", "Najlepiej w weekend."),
        PomyslNaPrezent(5, "Kubek termiczny", "Kuchnia", D("60"), D("120"), 3, "", "", ukryty=True),
        PomyslNaPrezent(6, "Plecak miejski", "Inne", D("200"), D("350"), 2, "", "", otrzymany=True),
    ]


_PRIORYTET_ELEKTRONIKA = {"wysoki": 1, "sredni": 2, "niski": 3}

# Pozycje automatyczne ukryte przez właściciela (id w przestrzeni prezentów).
_UKRYTE_AUTO = {ID_BIBLIOTEKA + 33}


def _z_elektroniki() -> list[PomyslNaPrezent]:
    from elektronika import mock as ele

    wynik = []
    for p in ele.get_wishlist():
        if not p.moze_byc_prezentem:
            continue
        cena = p.najtaniej.cena if p.najtaniej else p.cena_docelowa
        wynik.append(PomyslNaPrezent(
            ID_ELEKTRONIKA + p.id, p.nazwa, "Elektronika", cena, cena,
            _PRIORYTET_ELEKTRONIKA.get(p.priorytet, 2), "", p.notatka, "elektronika", p.id,
            ukryty=(ID_ELEKTRONIKA + p.id) in _UKRYTE_AUTO,
        ))
    return wynik


def _z_biblioteki() -> list[PomyslNaPrezent]:
    from biblioteka import mock as bib

    kategoria = {"ksiazka": "Książki", "komiks": "Książki", "film": "Filmy", "serial": "Filmy", "gra": "Gry"}
    return [
        PomyslNaPrezent(
            ID_BIBLIOTEKA + p.id, p.tytul, kategoria.get(p.typ, "Inne"), None, None,
            p.priorytet if p.priorytet in PRIORYTETY else 2, "", "", "biblioteka", p.id,
            ukryty=(ID_BIBLIOTEKA + p.id) in _UKRYTE_AUTO,
        )
        for p in bib.get_items(status="chce")
    ]


def _wszystkie() -> list[PomyslNaPrezent]:
    ust = get_sources_settings()
    lista = _wlasne()
    if ust.elektronika:
        lista += _z_elektroniki()
    if ust.biblioteka:
        lista += _z_biblioteki()
    return sorted(lista, key=lambda p: (p.priorytet, p.nazwa))


def _rezerwacje() -> list[Rezerwacja]:
    """Rezerwacje gości. Prywatne: nie wolno ich zwracać w funkcjach dla właściciela."""
    teraz = timezone.now()
    return [
        Rezerwacja(1, 3, "Ciocia Ala", teraz - timedelta(days=4)),
        Rezerwacja(2, ID_ELEKTRONIKA + 3, "", teraz - timedelta(days=1)),
    ]


def _na_goscia(p: PomyslNaPrezent, zarezerwowane: set[int] | None) -> PomyslGoscia:
    return PomyslGoscia(
        p.id, p.nazwa, p.kategoria, p.cena_od, p.cena_do, p.priorytet, p.link, p.notatka,
        zarezerwowany=None if zarezerwowane is None else p.id in zarezerwowane,
    )


# ------------------------------------------------------------------ właściciel (bez rezerwacji!)

# TODO(backend): wszystkie pozycje listy (własne + automatyczne z Elektroniki i Biblioteki,
# zgodnie z ustawieniami źródeł), ze statusem aktywna / ukryta / otrzymana. BEZ rezerwacji.
def get_gift_ideas_owner(status: str | None = None) -> list[PomyslNaPrezent]:
    return [p for p in _wszystkie() if not status or p.status == status]


# TODO(backend): jedna pozycja (widok właściciela, bez rezerwacji).
def get_gift_idea_owner(id: int) -> PomyslNaPrezent | None:
    return next((p for p in _wszystkie() if p.id == id), None)


# TODO(backend): pozycje automatyczne (Elektronika z flagą moze_byc_prezentem, Biblioteka „chce”),
# również ukryte — do ekranu „Źródła”. Niezależne od włączenia źródła.
def get_auto_sources() -> list[PomyslNaPrezent]:
    return _z_elektroniki() + _z_biblioteki()


# TODO(backend): ustawienia źródeł automatycznych i kategorii Magazynu do „Tego już mam”.
def get_sources_settings() -> UstawieniaZrodel:
    return UstawieniaZrodel(elektronika=True, biblioteka=True, kategorie_magazynu=["Elektronika", "Narzędzia"])


# TODO(backend): linki dla gości (etykieta, data utworzenia, ważność w dniach). Token = podpis id linku.
def get_guest_links() -> list[LinkDlaGosci]:
    d = _dzis()
    return [
        LinkDlaGosci(1, "Rodzina — święta", d - timedelta(days=10), 60),
        LinkDlaGosci(2, "Znajomi z pracy", d - timedelta(days=2), 7),
        LinkDlaGosci(3, "Stary link (wyciekł)", d - timedelta(days=40), 90),
    ]


# TODO(backend): jeden link po id.
def get_guest_link(id: int) -> LinkDlaGosci | None:
    return next((l for l in get_guest_links() if l.id == id), None)


# TODO(backend): id unieważnionych linków (token z takim id odrzucamy mimo ważnego podpisu).
def get_revoked_links() -> set[int]:
    return {3}


# TODO(backend): zapis nowego linku; zwraca link z nadanym id (token liczy prezenty.tokeny.utworz_token).
def utworz_link(etykieta: str, waznosc_dni: int) -> LinkDlaGosci:
    nowe_id = max((l.id for l in get_guest_links()), default=0) + 1
    return LinkDlaGosci(nowe_id, etykieta, _dzis(), waznosc_dni)


# ------------------------------------------------------------------ wspólne (gość i właściciel)

# TODO(backend): okazje z kalendarza (urodziny, imieniny, święta) — najbliższe wystąpienia.
def get_occasions() -> list[Okazja]:
    d = _dzis()

    def najblizsza(miesiac: int, dzien: int) -> date:
        kandydat = date(d.year, miesiac, dzien)
        return kandydat if kandydat >= d else date(d.year + 1, miesiac, dzien)

    lista = [
        Okazja("Urodziny", najblizsza(3, 14)),
        Okazja("Imieniny", najblizsza(5, 8)),
        Okazja("Święta Bożego Narodzenia", najblizsza(12, 24)),
    ]
    return sorted(lista, key=lambda o: o.data)


# TODO(backend): najbliższa okazja (z kalendarza).
def get_next_occasion() -> Okazja | None:
    lista = get_occasions()
    return lista[0] if lista else None


# TODO(backend): rozmiary i preferencje właściciela (widzą je goście).
def get_preferences() -> Preferencje:
    return Preferencje(
        rozmiary={"koszulka / bluza": "L", "spodnie": "32/34", "buty": "44", "rękawiczki": "M"},
        ulubione_kolory=["ciemna zieleń", "grafit", "bursztyn"],
        ulubione_marki=["Fiskars", "Lamy", "Sony"],
        czego_nie_kupowac=["perfumy", "słodycze", "ozdoby „do postawienia”"],
    )


# ------------------------------------------------------------------ gość

# TODO(backend): pozycje widoczne dla gości (tylko aktywne). z_rezerwacjami=False dla podglądu
# właściciela: wtedy zarezerwowany = None (właściciel nie może się dowiedzieć, co jest zarezerwowane).
def get_gift_ideas_guest(z_rezerwacjami: bool = True) -> list[PomyslGoscia]:
    zarez = {r.pomysl_id for r in _rezerwacje()} if z_rezerwacjami else None
    return [_na_goscia(p, zarez) for p in _wszystkie() if p.status == "aktywna"]


# TODO(backend): jedna pozycja dla gościa (None, gdy nie istnieje albo nie jest aktywna).
def get_gift_idea_guest(id: int, z_rezerwacjami: bool = True) -> PomyslGoscia | None:
    return next((p for p in get_gift_ideas_guest(z_rezerwacjami) if p.id == id), None)


# TODO(backend): zapis rezerwacji (nick opcjonalny). Zwraca rezerwację z nadanym id;
# id trafia do podpisanego ciasteczka przeglądarki, żeby dało się ją cofnąć tylko stamtąd.
def zarezerwuj(pomysl_id: int, nick: str = "") -> Rezerwacja:
    nowe_id = max((r.id for r in _rezerwacje()), default=0) + pomysl_id
    return Rezerwacja(nowe_id, pomysl_id, nick, timezone.now())


# TODO(backend): usunięcie rezerwacji (widok sprawdza wcześniej, że id jest w ciasteczku tej przeglądarki).
def cofnij_rezerwacje(rezerwacja_id: int) -> bool:
    return True


# TODO(backend): opcjonalnie agent przez Claude API, wyłącznie na danych z prezenty.
def zaproponuj(budzet: Decimal | None, okazja: str = "", pomin: Collection[int] = ()) -> list[PomyslNaPrezent]:
    """2–3 propozycje: aktywne pozycje mieszczące się w budżecie, najpierw wyższy priorytet.

    pomin: id pozycji do pominięcia (np. zarezerwowane — wylicza widok gościa).
    okazja: na razie bez wpływu na wynik (agent mógłby ją uwzględnić).
    """
    kandydaci = [
        p for p in _wszystkie()
        if p.status == "aktywna" and p.id not in pomin
        and (budzet is None or p.cena_od is None or p.cena_od <= budzet)
    ]
    # Pozycje z ceną przed pozycjami bez ceny, potem priorytet.
    kandydaci.sort(key=lambda p: (p.priorytet, p.cena_od is None, p.cena_od or 0))
    return kandydaci[:3]


# TODO(backend): „Tego już mam”: tytuły z Biblioteki (status inny niż „chce”) + nazwy przedmiotów
# z Magazynu tylko z kategorii wybranych przez właściciela. Bez lokalizacji, ilości, ocen i notatek.
def get_owned_for_guests() -> JuzMam:
    from biblioteka import mock as bib
    from magazyn import mock as mag

    kategorie = set(get_sources_settings().kategorie_magazynu)
    return JuzMam(
        biblioteka=sorted({p.tytul for p in bib.get_items() if p.status != "chce"}),
        magazyn=sorted({p.nazwa for p in mag.get_items() if p.kategoria in kategorie}),
    )


# TODO(backend): pomysły ogólne na wypadek pustej listy (karty podarunkowe, doświadczenia).
def get_general_ideas() -> list[PomyslOgolny]:
    D = Decimal
    return [
        PomyslOgolny("Karta podarunkowa do księgarni", "Zawsze trafiona — lista „chcę przeczytać” jest długa.",
                     D("50"), D("200")),
        PomyslOgolny("Karta podarunkowa Steam / GOG", "Na gry z listy życzeń.", D("50"), D("200")),
        PomyslOgolny("Wspólne wyjście: escape room", "Doświadczenie zamiast rzeczy.", D("100"), D("250")),
        PomyslOgolny("Warsztaty kulinarne", "Najlepiej kuchnia azjatycka.", D("150"), D("350")),
        PomyslOgolny("Dobra kawa ziarnista", "Jasno palona, 1 kg.", D("60"), D("150")),
    ]
