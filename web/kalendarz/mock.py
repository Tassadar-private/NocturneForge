"""Dane przykładowe modułu kalendarz.

Encje z docs/ekrany_modulow.md („baza danych”): WYDARZENIE (etag, sync_token), REGULA_POWTARZANIA.
Daty są liczone względem bieżącego tygodnia, żeby widok zawsze miał co pokazać.
Wystąpienia wydarzeń cyklicznych mają id „<seria>-RRRRMMDD” i wspólne seria_id.

Każda funkcja publiczna = jedno miejsce do zastąpienia przez backend (BACKEND_TODO.md).
"""

from __future__ import annotations

import calendar as std_calendar
import re
from dataclasses import dataclass, field, replace
from datetime import date, datetime, time, timedelta

from django.utils import timezone

from wspolne import mock as wspolne_mock

RODZAJE = {
    "kilkugodzinne": "Wydarzenie kilkugodzinne",
    "okresowe": "Jednodniowe okresowe",
    "kilkudniowe": "Wydarzenie kilkudniowe",
    "calodniowe": "Całodniowe",
}

DNI_TYGODNIA = ["pn", "wt", "śr", "cz", "pt", "sb", "nd"]

# Szukanie terminu: odstęp od innych wydarzeń i godziny, w których proponujemy nowy termin.
ODSTEP_MIN = 45
DZIEN_OD, DZIEN_DO = time(7), time(22)
SZUKAJ_DNI = 30  # ile dni naprzód szukać, gdy żądany dzień jest zajęty
SERIA_DNI, SERIA_MAKS = 366, 60  # ile wystąpień serii sprawdzać: rok naprzód, najwyżej 60


@dataclass
class Kalendarz:
    id: int
    nazwa: str
    kolor: str
    sync_token: str = ""  # Google Calendar syncToken (agent Kalendarz)


@dataclass
class RegulaPowtarzania:
    czestotliwosc: str  # "codziennie" | "co_tydzien" | "co_miesiac" | "co_rok"
    interwal: int = 1
    dni_tygodnia: list[int] = field(default_factory=list)  # 0 = poniedziałek
    koniec_typ: str = "nigdy"  # "nigdy" | "data" | "liczba"
    koniec_data: date | None = None
    liczba_wystapien: int | None = None

    def opis(self) -> str:
        # Odmiana: co tydzień, co 2 tygodnie, co 5 tygodni.
        nazwy = {"codziennie": ("dzień", "dni", "dni"), "co_tydzien": ("tydzień", "tygodnie", "tygodni"),
                 "co_miesiac": ("miesiąc", "miesiące", "miesięcy"), "co_rok": ("rok", "lata", "lat")}
        n = self.interwal
        forma = 0 if n == 1 else 1 if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else 2
        co = "co " + (f"{n} " if n > 1 else "") + nazwy.get(self.czestotliwosc, ("?",) * 3)[forma]
        if self.czestotliwosc == "co_tydzien" and self.dni_tygodnia:
            co += " (" + ", ".join(DNI_TYGODNIA[d] for d in sorted(self.dni_tygodnia)) + ")"
        if self.koniec_typ == "data" and self.koniec_data:
            co += f", do {self.koniec_data:%d.%m.%Y}"
        elif self.koniec_typ == "liczba" and self.liczba_wystapien:
            co += f", {self.liczba_wystapien} razy"
        return co.capitalize()

    def przesunieta(self, o_dni: int) -> RegulaPowtarzania:
        """Ta sama reguła po przesunięciu serii o `o_dni` (zmieniają się dni tygodnia)."""
        return replace(self, dni_tygodnia=sorted((d + o_dni) % 7 for d in self.dni_tygodnia))

    def wystapienia(self, od: date, ile: int, do: date | None = None) -> list[date]:
        """Najwyżej `ile` dat serii od dnia `od` (do dnia `do` włącznie).
        Jak w RRULE: miesiące bez danego dnia (np. 31) i lata bez 29 lutego są pomijane."""
        # TODO(backend): rozwinięcie reguły (RRULE) po stronie backendu.
        if self.koniec_typ == "liczba" and self.liczba_wystapien:
            ile = min(ile, self.liczba_wystapien)
        if self.koniec_typ == "data" and self.koniec_data:
            do = min(do, self.koniec_data) if do else self.koniec_data
        wynik: list[date] = []
        for d in self._daty(od):
            if len(wynik) >= ile or (do and d > do):
                break
            wynik.append(d)
        return wynik

    def _daty(self, od: date):
        try:
            if self.czestotliwosc == "codziennie":
                for k in range(1000):
                    yield od + timedelta(days=k * self.interwal)
            elif self.czestotliwosc == "co_tydzien":
                pn = poczatek_tygodnia(od)
                for k in range(1000):
                    for dzien in sorted(self.dni_tygodnia or [od.weekday()]):
                        d = pn + timedelta(weeks=k * self.interwal, days=dzien)
                        if d >= od:
                            yield d
            elif self.czestotliwosc in ("co_miesiac", "co_rok"):
                krok = self.interwal * (12 if self.czestotliwosc == "co_rok" else 1)
                for k in range(1000):
                    rok, mies = divmod(od.year * 12 + od.month - 1 + k * krok, 12)
                    if rok > date.max.year:
                        return
                    if od.day <= std_calendar.monthrange(rok, mies + 1)[1]:
                        yield date(rok, mies + 1, od.day)
        except OverflowError:  # koniec zakresu dat Pythona
            return


@dataclass
class Wydarzenie:
    id: str
    tytul: str
    rodzaj: str  # klucz z RODZAJE
    start: datetime
    koniec: datetime
    kategoria_id: int
    kalendarz_id: int = 1
    miejsce: str = ""
    caly_dzien: bool = False
    status: str = "potwierdzone"  # "potwierdzone" | "wstepne"
    seria_id: str | None = None
    regula: RegulaPowtarzania | None = None
    przypomnienia_min: list[int] = field(default_factory=list)
    pliki: list[str] = field(default_factory=list)
    opis: str = ""
    etag: str = ""
    # Widoczne dla gości: tylko tytuł i czas (bez opisu, plików, uczestników, kategorii).
    udostepnione: bool = False

    @property
    def cykliczne(self) -> bool:
        return self.seria_id is not None

    def dni(self) -> list[date]:
        """Dni, w które wydarzenie trwa (dla widoków tygodnia i miesiąca).
        Koniec o północy nie zajmuje kolejnego dnia."""
        d = timezone.localtime(self.start).date()
        koniec = timezone.localtime(self.koniec)
        k = koniec.date()
        if k > d and koniec.time() == time(0, 0):
            k -= timedelta(days=1)
        wynik = []
        while d <= k:
            wynik.append(d)
            d += timedelta(days=1)
        return wynik


@dataclass
class SzablonWydarzenia:
    id: int
    nazwa: str
    tytul: str
    czas_trwania_min: int
    kategoria_id: int
    rodzaj: str = "kilkugodzinne"


@dataclass
class WolnyTermin:
    start: datetime
    koniec: datetime
    # Tylko z propose_slot: "zadany" | "po_ostatnim" | "inna_godzina" | "inny_dzien".
    sposob: str = ""
    regula: RegulaPowtarzania | None = None  # reguła serii po ewentualnej zmianie dnia

    @property
    def minuty(self) -> int:
        return int((self.koniec - self.start).total_seconds() // 60)


@dataclass
class Konflikt:
    wydarzenie: Wydarzenie
    nakladanie_min: int


@dataclass
class WynikSzybkiegoDodania:
    tytul: str
    rodzaj: str
    start: datetime
    koniec: datetime
    miejsce: str
    rozpoznane: list[str]  # które fragmenty tekstu zostały rozpoznane


# ---------------------------------------------------------------- pomocnicze

def _dt(d: date, h: int, m: int = 0) -> datetime:
    return timezone.make_aware(datetime.combine(d, time(h, m)))


def poczatek_tygodnia(d: date) -> date:
    return d - timedelta(days=d.weekday())


def _dzis() -> date:
    return timezone.localdate()


def _wszystkie() -> list[Wydarzenie]:
    """Zbiór przykładowy: ±10 tygodni od bieżącego tygodnia."""
    pn = poczatek_tygodnia(_dzis())
    w = [
        Wydarzenie("e1", "Spotkanie z Anną", "kilkugodzinne", _dt(pn + timedelta(2), 18), _dt(pn + timedelta(2), 20), 5,
                   miejsce="Kawiarnia Ruta", przypomnienia_min=[60], etag='"e1-3"'),
        Wydarzenie("e7", "Serwis pralki", "kilkugodzinne", _dt(pn + timedelta(2), 18, 30), _dt(pn + timedelta(2), 19, 30), 2,
                   miejsce=HOMEBASE_ADRES, opis="Konflikt z „Spotkanie z Anną”.", etag='"e7-1"'),
        Wydarzenie("e2", "Dentysta", "kilkugodzinne", _dt(pn + timedelta(3), 9), _dt(pn + timedelta(3), 10), 3,
                   miejsce="Przychodnia Centrum", przypomnienia_min=[1440, 60], etag='"e2-1"'),
        Wydarzenie("e5", "Rozmowa techniczna (rekrutacja)", "kilkugodzinne", _dt(pn + timedelta(1), 14), _dt(pn + timedelta(1), 15), 1,
                   miejsce="online", status="wstepne", przypomnienia_min=[30], etag='"e5-2"'),
        Wydarzenie("e6", "Blok nauki: sieci", "kilkugodzinne", _dt(pn + timedelta(3), 19), _dt(pn + timedelta(3), 21), 4,
                   miejsce=HOMEBASE_ADRES, etag='"e6-1"'),
        Wydarzenie("e4", "Urodziny mamy", "calodniowe", _dt(pn + timedelta(6), 0), _dt(pn + timedelta(7), 0), 5,
                   caly_dzien=True, przypomnienia_min=[10080, 1440], etag='"e4-1"', udostepnione=True),
        Wydarzenie("e3", "Wyjazd: Kraków", "kilkudniowe", _dt(pn + timedelta(11), 16), _dt(pn + timedelta(13), 20), 6,
                   miejsce="Kraków, Hotel Wawel", pliki=["bilet_pkp.pdf"], etag='"e3-4"'),
        Wydarzenie("e8", "Koncert", "kilkugodzinne", _dt(pn + timedelta(16), 20), _dt(pn + timedelta(16), 22, 30), 5,
                   miejsce="Filharmonia", etag='"e8-1"', opis="Bilety w skrzynce.", udostepnione=True),
        Wydarzenie("e9", "Przegląd auta", "kilkugodzinne", _dt(pn - timedelta(5), 8), _dt(pn - timedelta(5), 9, 30), 2,
                   miejsce="Stacja kontroli", etag='"e9-2"'),
        Wydarzenie("e10", "Urlop", "calodniowe", _dt(pn + timedelta(21), 0), _dt(pn + timedelta(26), 0), 6,
                   caly_dzien=True, etag='"e10-1"', udostepnione=True),
    ]
    # Seria: trening pn / śr / pt 7:00–8:00
    trening = RegulaPowtarzania("co_tydzien", 1, [0, 2, 4])
    # Seria: podlewanie kwiatów co sobotę (jednodniowe okresowe)
    podlewanie = RegulaPowtarzania("co_tydzien", 1, [5], "data", pn + timedelta(70))
    for tydz in range(-10, 11):
        p = pn + timedelta(weeks=tydz)
        for dzien in trening.dni_tygodnia:
            d = p + timedelta(dzien)
            w.append(Wydarzenie(f"trening-{d:%Y%m%d}", "Trening siłowy", "okresowe", _dt(d, 7), _dt(d, 8), 3,
                                miejsce="Siłownia", seria_id="trening", regula=trening, przypomnienia_min=[30],
                                etag=f'"tr-{d:%m%d}"'))
        d = p + timedelta(5)
        if d <= podlewanie.koniec_data:
            w.append(Wydarzenie(f"kwiaty-{d:%Y%m%d}", "Podlewanie kwiatów", "okresowe", _dt(d, 10), _dt(d, 10, 30), 2,
                                miejsce=HOMEBASE_ADRES, seria_id="kwiaty", regula=podlewanie, etag=f'"kw-{d:%m%d}"'))
    return sorted(w, key=lambda e: e.start)


# TODO(backend): domyślne miejsce wydarzeń z HomeBase (lokalizacja bazowa).
HOMEBASE_ADRES = "Dom: ul. Przykładowa 1, Warszawa"


def get_home_location() -> str:
    return HOMEBASE_ADRES


# ---------------------------------------------------------------- odczyt

# TODO(backend): kalendarze użytkownika (Google Calendar + sync_token).
def get_calendars() -> list[Kalendarz]:
    return [
        Kalendarz(1, "Prywatny", "niebieski", "CPDAlvWDx70CEPDAlvWDx70CGAU="),
        Kalendarz(2, "Praca", "zielony", "CKCbmqmDx70CEKCbmqmDx70CGAU="),
        Kalendarz(3, "Rodzina (wspólny)", "fioletowy"),
    ]


# TODO(backend): kategorie wydarzeń (KATEGORIA, modul="kalendarz").
def get_categories():
    return wspolne_mock.get_categories("kalendarz")


# TODO(backend): wydarzenia (z rozwiniętymi wystąpieniami serii) nachodzące na [start, end] (daty włącznie).
def get_week_events(start: date, end: date) -> list[Wydarzenie]:
    return [e for e in _wszystkie() if any(start <= d <= end for d in e.dni())]


# TODO(backend): wydarzenia nachodzące na miesiąc (rok, miesiac).
def get_month_events(rok: int, miesiac: int) -> list[Wydarzenie]:
    pierwszy = date(rok, miesiac, 1)
    ostatni = (pierwszy.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    return get_week_events(pierwszy, ostatni)


@dataclass(frozen=True)
class ZajetyBlok:
    """Widok gościa: zajęty termin. tytul tylko dla wydarzeń „udostępnione”, inaczej "".
    Celowo bez id, opisu, miejsca, plików, uczestników i kategorii."""

    start: datetime
    koniec: datetime
    caly_dzien: bool = False
    tytul: str = ""

    def dni(self) -> list[date]:
        ostatni = (self.koniec - timedelta(microseconds=1)).date() if self.caly_dzien else self.koniec.date()
        wynik, d = [], self.start.date()
        while d <= max(ostatni, self.start.date()):
            wynik.append(d)
            d += timedelta(days=1)
        return wynik


# TODO(backend): zajęte bloki w [start, end] dla gościa (wydarzenia wstępne pomijane);
# tytuł tylko dla wydarzeń z flagą „udostępnione”. Nic poza polami ZajetyBlok nie wychodzi.
def get_shared_busy(start: date, end: date) -> list[ZajetyBlok]:
    return [
        ZajetyBlok(e.start, e.koniec, e.caly_dzien, e.tytul if e.udostepnione else "")
        for e in get_week_events(start, end)
        if e.status != "wstepne"
    ]


# TODO(backend): zajęte bloki dla niezalogowanych (sprawdzenie terminu) — wyłącznie czas,
# bez tytułów, nawet dla wydarzeń „udostępnione”.
def get_public_busy(start: date, end: date) -> list[ZajetyBlok]:
    return [ZajetyBlok(b.start, b.koniec, b.caly_dzien) for b in get_shared_busy(start, end)]


# TODO(backend): jedno wydarzenie / wystąpienie po id (None, gdy brak).
def get_event(id: str) -> Wydarzenie | None:
    return next((e for e in _wszystkie() if e.id == id), None)


# TODO(backend): kilka wydarzeń po id (kolejność jak w ids, nieznane pomijane).
def get_events(ids: list[str]) -> list[Wydarzenie]:
    po_id = {e.id: e for e in _wszystkie()}
    return [po_id[i] for i in ids if i in po_id]


# TODO(backend): wyszukiwanie po tekście (tytuł, miejsce, opis), zakresie dat i kategorii.
def search_events(tekst: str = "", od: date | None = None, do: date | None = None,
                  kategoria_id: int | None = None, limit: int = 50) -> list[Wydarzenie]:
    t = (tekst or "").strip().lower()
    wynik = []
    for e in _wszystkie():
        if t and t not in f"{e.tytul} {e.miejsce} {e.opis}".lower():
            continue
        dni = e.dni()
        if od and dni[-1] < od:
            continue
        if do and dni[0] > do:
            continue
        if kategoria_id and e.kategoria_id != kategoria_id:
            continue
        wynik.append(e)
    return wynik[:limit]


# TODO(backend): szablony do szybkiego dodawania.
def get_templates() -> list[SzablonWydarzenia]:
    return [
        SzablonWydarzenia(1, "Trening (1 h)", "Trening", 60, 3),
        SzablonWydarzenia(2, "Blok nauki (2 h)", "Blok nauki", 120, 4),
        SzablonWydarzenia(3, "Spotkanie (1,5 h)", "Spotkanie", 90, 5),
        SzablonWydarzenia(4, "Wizyta lekarska (1 h)", "Wizyta", 60, 3),
    ]


def get_template(id: int) -> SzablonWydarzenia | None:
    return next((s for s in get_templates() if s.id == id), None)


# ---------------------------------------------------------------- logika (atrapy)

def _blokujace(pomin_ids: list[str] | None = None) -> list[Wydarzenie]:
    """Wydarzenia, które zajmują termin: bez całodniowych, wstępnych i pominiętych (id albo seria_id)."""
    pomin = set(pomin_ids or [])
    return [e for e in _wszystkie()
            if not (e.caly_dzien or e.status == "wstepne" or e.id in pomin or (e.seria_id and e.seria_id in pomin))]


def terminy_serii(start: datetime, koniec: datetime, regula: RegulaPowtarzania | None) -> list[tuple[datetime, datetime]]:
    """Terminy do sprawdzenia: samo wydarzenie albo wystąpienia serii (rok naprzód, najwyżej SERIA_MAKS)."""
    if regula is None:
        return [(start, koniec)]
    # Godziny liczone w strefie wydarzenia, żeby zmiana czasu nie przesuwała wystąpień.
    pierwszy = start.date()
    return [(start + timedelta(days=(d - pierwszy).days), koniec + timedelta(days=(d - pierwszy).days))
            for d in _dni_serii(regula, pierwszy)]


def _dni_serii(regula: RegulaPowtarzania, od: date) -> list[date]:
    # Pierwsze wystąpienie zawsze, dalsze najwyżej rok naprzód.
    dni = regula.wystapienia(od, SERIA_MAKS)
    return [d for d in dni if d == dni[0] or (d - od).days <= SERIA_DNI]


# TODO(backend): konflikty = wydarzenia potwierdzone nachodzące na [start, koniec), z pominięciem pomin_ids
# (id wydarzeń albo seria_id). Z regułą: konflikty wszystkich sprawdzanych wystąpień serii.
def check_conflicts(start: datetime, koniec: datetime, pomin_ids: list[str] | None = None,
                    regula: RegulaPowtarzania | None = None) -> list[Konflikt]:
    blokujace = _blokujace(pomin_ids)
    wynik = []
    for s, k in terminy_serii(start, koniec, regula):
        for e in blokujace:
            a, b = max(s, e.start), min(k, e.koniec)
            if a < b:
                wynik.append(Konflikt(e, int((b - a).total_seconds() // 60)))
    return wynik


# TODO(backend): duplikaty = ten sam tytuł (bez wielkości liter) i ten sam start.
def find_duplicates(tytul: str, start: datetime) -> list[Wydarzenie]:
    return [e for e in _wszystkie() if e.tytul.lower() == (tytul or "").strip().lower() and e.start == start]


def _minuta(t: time) -> int:
    return t.hour * 60 + t.minute


def _o_minucie(d: date, minuta: int) -> datetime:
    """Dzień + minuta doby (1440 = północ na koniec dnia)."""
    return _dt(d + timedelta(days=minuta // 1440), minuta % 1440 // 60, minuta % 60)


def _zajete_minuty(dni: list[date], blokujace: list[Wydarzenie]) -> list[tuple[int, int]]:
    """Zajęte przedziały (minuty doby) zsumowane ze wszystkich podanych dni, scalone i posortowane.
    Dla serii: pora wolna w tej sumie jest wolna w każdym wystąpieniu."""
    szukane = set(dni)
    surowe = []
    for e in blokujace:
        s, k = timezone.localtime(e.start), timezone.localtime(e.koniec)
        for d in szukane.intersection(e.dni()):
            surowe.append((_minuta(s.time()) if s.date() == d else 0, _minuta(k.time()) if k.date() == d else 1440))
    wynik: list[tuple[int, int]] = []
    for a, b in sorted(surowe):
        if wynik and a <= wynik[-1][1]:
            wynik[-1] = (wynik[-1][0], max(wynik[-1][1], b))
        else:
            wynik.append((a, b))
    return wynik


def _najwczesniej(d: date) -> int:
    """Dziś nie proponujemy godzin, które już minęły (zaokrąglenie w górę do 5 min)."""
    if d != _dzis():
        return 0
    return -(-(_minuta(timezone.localtime().time()) + 1) // 5) * 5


# TODO(backend): wolne terminy o długości ≥ czas_min w godzinach [godz_od, godz_do] każdego dnia z [od, do]
# (bez terminów z przeszłości). Z regułą: pory wolne we wszystkich wystąpieniach serii zaczynającej się danego dnia.
def find_free_slots(od: date, do: date, czas_min: int = 60, godz_od: time = time(8), godz_do: time = time(22),
                    limit: int = 30, regula: RegulaPowtarzania | None = None) -> list[WolnyTermin]:
    blokujace = _blokujace()
    wynik: list[WolnyTermin] = []
    d = max(od, _dzis())
    while d <= do and len(wynik) < limit:
        dni = _dni_serii(regula, d) if regula else [d]
        if d in dni:
            kursor, koniec_dnia = max(_minuta(godz_od), _najwczesniej(d)), _minuta(godz_do)
            for a, b in _zajete_minuty(dni, blokujace) + [(koniec_dnia, koniec_dnia)]:
                a = min(a, koniec_dnia)
                if a - kursor >= czas_min:
                    wynik.append(WolnyTermin(_o_minucie(d, kursor), _o_minucie(d, a), regula=regula))
                kursor = max(kursor, b)
        d += timedelta(days=1)
    return wynik[:limit]


def _pora_w_dniu(zajete: list[tuple[int, int]], trwa: int, zadana: int, od: int, do: int,
                 najwczesniej: int) -> tuple[int, str] | None:
    """Pora (minuta doby) w jednym dniu: żądana → 45 min po ostatnim wydarzeniu → inna luka, najbliższa żądanej."""
    if zadana >= najwczesniej and zadana + trwa <= 1440 and all(zadana + trwa <= a or zadana >= b for a, b in zajete):
        return zadana, "zadany"
    od = max(od, najwczesniej)
    if zajete:
        po_ostatnim = max(zajete[-1][1] + ODSTEP_MIN, od)
        if po_ostatnim + trwa <= do:
            return po_ostatnim, "po_ostatnim"
    kandydaci = [od] + [b + ODSTEP_MIN for _, b in zajete] + [a - ODSTEP_MIN - trwa for a, _ in zajete]
    pasuje = [m for m in kandydaci if od <= m and m + trwa <= do
              and all(m + trwa + ODSTEP_MIN <= a or m >= b + ODSTEP_MIN for a, b in zajete)]
    return (min(pasuje, key=lambda m: abs(m - zadana)), "inna_godzina") if pasuje else None


# TODO(backend): propozycja terminu („Przesuń” w oknie konfliktu, „Preferowana godzina” w wolnych terminach).
def propose_slot(start: datetime, koniec: datetime, pomin_ids: list[str] | None = None,
                 regula: RegulaPowtarzania | None = None, do_dnia: date | None = None,
                 godz_od: time = DZIEN_OD, godz_do: time = DZIEN_DO) -> WolnyTermin | None:
    """Termin tej samej długości: żądany, jeśli wolny → ten sam dzień (45 min po ostatnim wydarzeniu,
    potem inne luki) → kolejne dni. Seria: pora musi być wolna w każdym sprawdzanym wystąpieniu,
    a zmiana dnia przesuwa całą serię. Istniejące wydarzenia nie są ruszane."""
    blokujace = _blokujace(pomin_ids)
    s, k = timezone.localtime(start), timezone.localtime(koniec)
    if regula is None and k.date() != s.date():
        return _propozycja_wielodniowa(s, k, blokujace, do_dnia, godz_do)
    pierwszy, dni_naprzod = s.date(), SZUKAJ_DNI
    if regula is not None:
        daty = regula.wystapienia(start.date(), 1)
        if not daty:
            return None
        roznica = (s.date() - start.date()).days  # inna strefa: lokalnie może to być sąsiedni dzień
        regula = regula.przesunieta(roznica)
        pierwszy = daty[0] + timedelta(days=roznica)
        if regula.czestotliwosc == "co_tydzien":
            # Po 7 dniach układ się powtarza; „dni robocze” zostają dniami roboczymi.
            dni_naprzod = 0 if regula.dni_tygodnia == [0, 1, 2, 3, 4] else 6
    trwa = int((koniec - start).total_seconds() // 60)
    for i in range(dni_naprzod + 1):
        d = pierwszy + timedelta(days=i)
        if do_dnia and d > do_dnia:
            break
        nowa = regula.przesunieta(i) if regula else None
        dni = _dni_serii(nowa, d) if nowa else [d]
        if d not in dni:
            continue
        pora = _pora_w_dniu(_zajete_minuty(dni, blokujace), trwa, _minuta(s.time()), _minuta(godz_od),
                            _minuta(godz_do), _najwczesniej(d))
        if pora:
            return WolnyTermin(_o_minucie(d, pora[0]), _o_minucie(d, pora[0] + trwa),
                               pora[1] if i == 0 else "inny_dzien", nowa)
    return None


def _propozycja_wielodniowa(s: datetime, k: datetime, blokujace: list[Wydarzenie], do_dnia: date | None,
                            godz_do: time) -> WolnyTermin | None:
    """Kilkudniowe: 45 min po ostatnim wydarzeniu dnia startu, potem kolejne dni o tej samej godzinie.
    Całodniowe (północ–północ) przesuwają się tylko o pełne dni."""
    def wolny(a, b):
        return not any(a < e.koniec and e.start < b for e in blokujace)

    if wolny(s, k):
        return WolnyTermin(s, k, "zadany")
    calodniowe = s.time() == k.time() == time(0)
    zajete = _zajete_minuty([s.date()], blokujace)
    if not calodniowe and zajete:
        minuta = max(zajete[-1][1] + ODSTEP_MIN, _najwczesniej(s.date()))
        if minuta <= _minuta(godz_do):
            a = _o_minucie(s.date(), minuta)
            if wolny(a, a + (k - s)):
                return WolnyTermin(a, a + (k - s), "po_ostatnim")
    for i in range(1, SZUKAJ_DNI + 1):
        o = timedelta(days=i)
        if do_dnia and s.date() + o > do_dnia:
            break
        if wolny(s + o, k + o):
            return WolnyTermin(s + o, k + o, "inny_dzien")
    return None


# TODO(backend): terminy dla wydarzeń dłuższych (kilka pełnych dni).
def find_free_ranges(od: date, ile_dni: int, limit: int = 5, naprzod: int = 60) -> list[tuple[WolnyTermin, list[Konflikt]]]:
    """Okresy po `ile_dni` pełnych dni, zaczynające się od `od` (nie wcześniej niż dziś) do `naprzod` dni dalej.
    Kilka dni zupełnie bez wydarzeń zdarza się rzadko (np. stały trening), więc zwracane są najbliższe okresy
    z najmniejszą liczbą kolizji, razem z listą tych kolizji. Pusta lista = okres całkiem wolny."""
    blokujace = _blokujace()
    od = max(od, _dzis())
    okresy = []
    for i in range(naprzod + 1):
        d = od + timedelta(days=i)
        a, b = _dt(d, 0), _dt(d + timedelta(days=ile_dni), 0)
        kolizje = [Konflikt(e, int((min(b, e.koniec) - max(a, e.start)).total_seconds() // 60))
                   for e in blokujace if a < e.koniec and e.start < b]
        okresy.append((WolnyTermin(a, b), kolizje))
    najmniej = min(len(k) for _, k in okresy)
    return [o for o in okresy if len(o[1]) == najmniej][:limit]


_GODZINA = re.compile(r"\b(\d{1,2}):(\d{2})\b")
_ZAKRES = re.compile(r"\b(\d{1,2}):(\d{2})\s*[-–]\s*(\d{1,2}):(\d{2})\b")
_DATA = re.compile(r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b")
_DNI = {"poniedziałek": 0, "wtorek": 1, "środa": 2, "środę": 2, "czwartek": 3, "piątek": 4, "sobota": 5, "sobotę": 5, "niedziela": 6, "niedzielę": 6}


# TODO(backend): rozpoznanie wydarzenia z tekstu (np. Claude API po stronie backendu). Tu: proste reguły.
def parse_quick_text(tekst: str, szablon_id: int | None = None) -> WynikSzybkiegoDodania:
    t = tekst.strip()
    niski = t.lower()
    rozpoznane = []
    dzien = _dzis() + timedelta(days=1)
    if "dziś" in niski or "dzis" in niski:
        dzien, _ = _dzis(), rozpoznane.append("dziś")
    elif "pojutrze" in niski:
        dzien, _ = _dzis() + timedelta(days=2), rozpoznane.append("pojutrze")
    elif "jutro" in niski:
        rozpoznane.append("jutro")
    else:
        for nazwa, nr in _DNI.items():
            if nazwa in niski:
                dzien = _dzis() + timedelta(days=(nr - _dzis().weekday()) % 7 or 7)
                rozpoznane.append(nazwa)
                break
        m = _DATA.search(t)
        if m:
            try:
                dzien = date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
                rozpoznane.append(m.group(0))
            except ValueError:
                pass
    szablon = get_template(szablon_id) if szablon_id else None
    czas = timedelta(minutes=szablon.czas_trwania_min if szablon else 60)
    z = _ZAKRES.search(t)
    if z:
        start = _dt(dzien, int(z.group(1)) % 24, int(z.group(2)) % 60)
        koniec = _dt(dzien, int(z.group(3)) % 24, int(z.group(4)) % 60)
        rozpoznane.append(z.group(0))
    else:
        g = _GODZINA.search(t)
        start = _dt(dzien, int(g.group(1)) % 24, int(g.group(2)) % 60) if g else _dt(dzien, 18)
        if g:
            rozpoznane.append(g.group(0))
        koniec = start + czas
    if koniec <= start:
        koniec = start + czas
    miejsce = ""
    m = re.search(r"\b(?:w|we|na)\s+([A-ZŁŚŻŹĆ][\wąćęłńóśźż\- ]+)$", t)
    if m:
        miejsce = m.group(1).strip()
        rozpoznane.append("miejsce: " + miejsce)
    tytul = t[: m.start()] if m else t
    tytul = re.sub(r"\b(dziś|dzis|jutro|pojutrze)\b", "", tytul, flags=re.I)
    tytul = _DATA.sub("", tytul)
    tytul = _ZAKRES.sub("", tytul)
    tytul = _GODZINA.sub("", tytul)
    tytul = re.sub(r"\s{2,}", " ", tytul).strip(" ,.-") or (szablon.tytul if szablon else "Nowe wydarzenie")
    return WynikSzybkiegoDodania(tytul, szablon.rodzaj if szablon else "kilkugodzinne", start, koniec,
                                 miejsce or HOMEBASE_ADRES, rozpoznane)


def przesun(e: Wydarzenie, o: timedelta) -> Wydarzenie:
    """Pomocnicze (nie backend): kopia wydarzenia przesunięta o `o`."""
    return replace(e, start=e.start + o, koniec=e.koniec + o)
