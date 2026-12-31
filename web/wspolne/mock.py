"""Dane przykładowe modułu wspolne.

Kształt danych według encji WSPÓLNE z docs/ekrany_modulow.md (sekcja „baza danych”):
UZYTKOWNIK, KONTAKT, LOKALIZACJA, PRZYPOMNIENIE, DOKUMENT, KATEGORIA, REJESTR_HASHY
oraz status agentów (sekcja AGENCI).

Każda funkcja publiczna to jedno miejsce do zastąpienia przez backend
(opis w BACKEND_TODO.md). Widoki nie sięgają do danych inaczej niż przez te funkcje.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from django.utils import timezone


@dataclass
class Uzytkownik:
    id: int
    nazwa: str
    strefa_czasowa: str = "Europe/Warsaw"


@dataclass
class Kontakt:
    id: int
    imie: str
    nazwisko: str
    rola: str  # np. "serwis", "najemca", "rekruter", "znajomy"
    email: str = ""
    telefon: str = ""


@dataclass
class Lokalizacja:
    id: int
    nazwa: str
    rodzic_id: int | None
    poziom: str  # "dom" | "pokoj" | "szafa" | "polka"
    kod_qr: str = ""


@dataclass
class Kategoria:
    id: int
    modul: str
    nazwa: str
    kolor: str = "niebieski"


@dataclass
class Przypomnienie:
    id: int
    modul: str
    tytul: str  # bez szczegółów wrażliwych (np. bez nazwy leku)
    kiedy: datetime
    kanal: str = "push"  # "push" | "mail"


@dataclass
class Dokument:
    id: int
    nazwa: str
    typ: str  # "paragon" | "faktura" | "umowa" | "zdjecie" | ...
    rozmiar_kb: int
    dodano: datetime


@dataclass
class WpisRejestruHashy:
    sha256: str
    nazwa: str
    lokalizacja_w_chmurze: str
    data: datetime
    zgodny: bool = True


@dataclass
class Agent:
    slug: str
    nazwa: str
    status: str  # "dziala" | "w_budowie" | "planowany"
    opis: str
    zrodla: list[str] = field(default_factory=list)
    przekazuje_do: list[str] = field(default_factory=list)
    ostatnie_uruchomienie: datetime | None = None
    kroki: list[str] = field(default_factory=list)


STATUSY_AGENTOW = {
    "dziala": "działa",
    "w_budowie": "w budowie",
    "planowany": "planowany",
}


def _teraz() -> datetime:
    return timezone.localtime()


# TODO(backend): lista agentów i ich status z tabeli / heartbeatów agentów.
def get_agents() -> list[Agent]:
    teraz = _teraz()
    return [
        Agent(
            "interfejs", "Własny interfejs WWW", "dziala",
            "Django + HTMX hostowane na VPS.",
            ["VPS NA GCP"], [], teraz - timedelta(minutes=3),
        ),
        Agent(
            "kalendarz", "Agent: Kalendarz", "w_budowie",
            "Synchronizacja z Google Calendar, zmiany przez syncToken.",
            ["Google Calendar (syncToken)"], ["Agent: Przypomnienia"], teraz - timedelta(hours=2),
            ["Pobierz zmiany od syncToken", "Zapisz z kontrolą etag", "Przekaż przypomnienia"],
        ),
        Agent(
            "magazyn", "Agent: Magazyn", "planowany",
            "Maile z zamówieniami i OCR paragonów; tworzy szkice do zatwierdzenia.",
            ["Gmail API (tylko odczyt)", "OCR paragonów"], ["Agent: Przypomnienia"],
        ),
        Agent(
            "biblioteka", "Agent: Biblioteka", "planowany",
            "Uzupełnia dane pozycji i pilnuje nowych odcinków.",
            ["TMDB", "IGDB", "Steam"], ["Agent: Przypomnienia (nowe odcinki)"],
        ),
        Agent(
            "wiedza", "Agent: Wiedza", "planowany",
            "Sesje nauki i terminy egzaminów.", [], ["Agent: Przypomnienia (sesje, egzaminy)"],
        ),
        Agent(
            "rzeczy_okresowe", "Agent: Rzeczy okresowe", "planowany",
            "Liczy następne terminy i eskalacje.", [], ["Agent: Przypomnienia"],
        ),
        Agent(
            "przypomnienia", "Agent: Przypomnienia", "planowany",
            "Zbiera przypomnienia ze wszystkich modułów i wysyła powiadomienia na telefon (bez szczegółów wrażliwych).",
            ["Kalendarz", "Magazyn", "Rzeczy okresowe", "Biblioteka", "Wiedza",
             "Inne: najem, follow-up z rekrutacji, kombucza, kontrola chmury"],
            ["Aplikacja na telefon"],
        ),
        Agent(
            "przepisy", "Agent przepisów (PC)", "planowany",
            "Na komputerze liczy SHA-256 każdego przepisu z treści i wysyła tylko nowe i zmienione.",
            ["Komputer (PC): przepisy"], ["VPS NA GCP", "Jedzenie"], None,
            [
                "SHA-256 każdego przepisu (nazwa + składniki + kroki)",
                "Jeden klucz całej listy: SHA-256 z posortowanych hashy",
                "Taki sam jak na VPS? Tak: nic nie wysyłaj",
                "Nie: porównanie list hashy",
                "Wysyłka tylko nowych i zmienionych (HTTPS + token, kolejka offline)",
            ],
        ),
        Agent(
            "kopie", "Wysyłka na chmurę", "planowany",
            "Z VPS tylko nowe pliki (te same hashe), szyfrowanie, wersje. Po potwierdzeniu kopii pliki znikają z VPS.",
            ["Baza danych", "Pliki na VPS"], ["Chmura", "Druga kopia offline (3-2-1)"], None,
            [
                "Wysyłka na chmurę",
                "Kopia w chmurze potwierdzona? Nie: ponów wysyłkę, pliki zostają",
                "Tak: usuń pliki z VPS, wpis w rejestrze hashy",
                "Okresowa kontrola chmury: każdy hash z rejestru ma zgodny plik",
                "Brak / niezgodny: alert, przywróć z komputera",
            ],
        ),
    ]


# TODO(backend): jeden agent po slug (None, gdy nie istnieje).
def get_agent(slug: str) -> Agent | None:
    return next((a for a in get_agents() if a.slug == slug), None)


# TODO(backend): ostatnie wpisy REJESTR_HASHY (sync kopii), najnowsze pierwsze.
def get_hash_registry(limit: int = 10) -> list[WpisRejestruHashy]:
    teraz = _teraz()
    wpisy = [
        WpisRejestruHashy("9f2c…a41e", "paragon_2026-12-02.jpg", "gs://nf-kopie/2026/12/", teraz - timedelta(days=1)),
        WpisRejestruHashy("1b07…c9d3", "umowa_najmu_m2.pdf", "gs://nf-kopie/2026/11/", teraz - timedelta(days=9)),
        WpisRejestruHashy("e4aa…0f12", "faktura_laptop.pdf", "gs://nf-kopie/2026/10/", teraz - timedelta(days=40), zgodny=False),
    ]
    return wpisy[:limit]


# TODO(backend): kontakty (KONTAKT), opcjonalnie filtrowane po roli.
def get_contacts(rola: str | None = None) -> list[Kontakt]:
    kontakty = [
        Kontakt(1, "Anna", "Kowalska", "znajomy", "anna@example.com", "600100200"),
        Kontakt(2, "Piotr", "Nowak", "najemca", "piotr@example.com", "601200300"),
        Kontakt(3, "Serwis", "AGD-Fix", "serwis", "serwis@example.com", "221234567"),
        Kontakt(4, "Ewa", "Zielińska", "rekruter", "ewa@example.com", ""),
        Kontakt(5, "Administracja", "Wspólnoty", "administracja", "admin@example.com", "223334455"),
    ]
    return [k for k in kontakty if rola is None or k.rola == rola]


# TODO(backend): drzewo LOKALIZACJA (dom › pokój › szafa › półka) jako płaska lista z rodzic_id.
def get_locations() -> list[Lokalizacja]:
    return [
        Lokalizacja(1, "Mieszkanie", None, "dom"),
        Lokalizacja(2, "Kuchnia", 1, "pokoj"),
        Lokalizacja(3, "Spiżarnia", 2, "szafa", "QR-SP"),
        Lokalizacja(4, "Półka górna", 3, "polka", "QR-SP-1"),
        Lokalizacja(5, "Półka dolna", 3, "polka", "QR-SP-2"),
        Lokalizacja(6, "Lodówka", 2, "szafa", "QR-LOD"),
        Lokalizacja(7, "Gabinet", 1, "pokoj"),
        Lokalizacja(8, "Regał", 7, "szafa", "QR-REG"),
        Lokalizacja(9, "Półka 2", 8, "polka", "QR-REG-2"),
        Lokalizacja(10, "Przedpokój", 1, "pokoj"),
        Lokalizacja(11, "Szafa wnękowa", 10, "szafa", "QR-SZ"),
    ]


def sciezka_lokalizacji(lok_id: int) -> str:
    """Pomocnicze (nie backend): „Mieszkanie › Kuchnia › Spiżarnia › Półka górna”."""
    po_id = {l.id: l for l in get_locations()}
    czesci = []
    biezaca = po_id.get(lok_id)
    while biezaca:
        czesci.append(biezaca.nazwa)
        biezaca = po_id.get(biezaca.rodzic_id) if biezaca.rodzic_id else None
    return " › ".join(reversed(czesci))


# TODO(backend): kategorie (KATEGORIA) dla modułu.
def get_categories(modul: str) -> list[Kategoria]:
    dane = {
        "kalendarz": ["Praca", "Dom", "Zdrowie", "Nauka", "Znajomi", "Wyjazdy"],
        "magazyn": ["Spożywcze", "Chemia", "Elektronika", "Narzędzia", "Ubrania"],
        "rzeczy_okresowe": ["zdrowie", "dom", "auto", "dokumenty", "finanse", "IT", "ludzie", "zwierzęta"],
        "finanse": ["Jedzenie", "Mieszkanie", "Transport", "Rozrywka", "Elektronika", "Wyjazdy", "Subskrypcje"],
    }
    kolory = ["niebieski", "zielony", "zolty", "czerwony", "fioletowy", "szary", "pomaranczowy", "turkusowy"]
    return [Kategoria(i + 1, modul, n, kolory[i % len(kolory)]) for i, n in enumerate(dane.get(modul, ["Ogólne"]))]


# TODO(backend): najbliższe przypomnienia ze wszystkich modułów (bez szczegółów wrażliwych).
def get_upcoming_reminders(limit: int = 12) -> list[Przypomnienie]:
    teraz = _teraz()
    wszystkie = [
        Przypomnienie(1, "rzeczy_okresowe", "Lek: dawka wieczorna", teraz + timedelta(hours=3)),
        Przypomnienie(2, "magazyn", "Zwrot pożyczonej wiertarki", teraz + timedelta(days=1)),
        Przypomnienie(3, "projekty", "Kombucza: pomiar pH", teraz + timedelta(days=2)),
        Przypomnienie(4, "nieruchomosc", "Termin czynszu (najem M2)", teraz + timedelta(days=4)),
        Przypomnienie(5, "wiedza", "Sesja nauki: sieci", teraz + timedelta(days=1, hours=5)),
        Przypomnienie(6, "finanse", "Opłata za VPS", teraz + timedelta(days=6)),
        Przypomnienie(7, "elektronika", "Czyszczenie filtra oczyszczacza", teraz + timedelta(days=9)),
        Przypomnienie(8, "kalendarz", "Spotkanie z Anną", teraz + timedelta(days=1, hours=8)),
        Przypomnienie(9, "trening", "Trening siłowy", teraz + timedelta(hours=18)),
        Przypomnienie(10, "jedzenie", "Zużyj najpierw: jogurt", teraz + timedelta(days=2, hours=4)),
        Przypomnienie(11, "planowanie", "Przegląd tygodnia", teraz + timedelta(days=3)),
        Przypomnienie(12, "biblioteka", "Zwrot książki do biblioteki", teraz + timedelta(days=5)),
        Przypomnienie(13, "wycieczki", "Pakowanie na wyjazd", teraz + timedelta(days=7)),
        Przypomnienie(14, "homebase", "Wymiana filtra w okapie", teraz + timedelta(days=8)),
        Przypomnienie(15, "praca", "Follow-up po rozmowie", teraz + timedelta(days=3, hours=6)),
        Przypomnienie(16, "rzeczy_okresowe", "Przegląd gaśnicy", teraz + timedelta(days=12)),
    ]
    # Najbliższe najpierw.
    return sorted(wszystkie, key=lambda p: p.kiedy)[:limit]


# ---------------------------------------------------------------------------
# Osoby z dostępem (poziomy dostępu, ekran „Dostępy”)
# ---------------------------------------------------------------------------

GRUPY_GOSCI = {"rodzina": "rodzina", "znajomi": "znajomi i inni"}


@dataclass(frozen=True)
class Osoba:
    """Gość z dostępem. moduly_dodatkowe: imiennie przyznane moduły (app_name).
    Liczą się tylko te z dostep.DO_PRZYZNANIA i tylko do daty wazne_do (włącznie)."""

    id: int
    nazwa: str
    grupa: str  # klucz GRUPY_GOSCI
    moduly_dodatkowe: frozenset[str] = frozenset()
    wazne_do: date | None = None  # None = bezterminowo
    login: str = ""  # tylko z bazą
    ma_haslo: bool = True  # False = konto czeka na hasło, nie da się zalogować

    @property
    def grupa_nazwa(self) -> str:
        return GRUPY_GOSCI.get(self.grupa, self.grupa)

    @property
    def wygasla(self) -> bool:
        return self.wazne_do is not None and self.wazne_do < timezone.localdate()


# Przykładowe osoby dla trybu bez bazy; z bazą: wspolne/osoby.py.
def get_osoby_z_dostepem() -> list[Osoba]:
    dzis = timezone.localdate()
    return [
        Osoba(1, "Anna", "rodzina"),  # tylko baza: Prezenty i Kalendarz
        Osoba(2, "Tomek", "znajomi", frozenset({"biblioteka"}), dzis + timedelta(days=90)),
        Osoba(3, "Marta", "rodzina", frozenset({"jedzenie", "wiedza"})),
        Osoba(4, "Piotr", "znajomi", frozenset({"biblioteka", "jedzenie"}), dzis - timedelta(days=3)),  # wygasł
    ]


def get_osoba(id: int) -> Osoba | None:
    return next((o for o in get_osoby_z_dostepem() if o.id == id), None)
