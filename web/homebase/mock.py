"""Dane przykładowe modułu homebase.

HomeBase korzysta z encji WSPÓLNE (LOKALIZACJA, KONTAKT) z docs/ekrany_modulow.md.
Każda funkcja publiczna = jedno miejsce do zastąpienia przez backend (BACKEND_TODO.md).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from django.utils import timezone

from wspolne import mock as wspolne_mock


@dataclass
class LokalizacjaBazowa:
    adres: str
    strefa_czasowa: str
    domyslne_miejsce_wydarzen: str


@dataclass
class MiejscePobytu:
    id: int
    nazwa: str
    typ: str  # "praca" | "uczelnia" | "wyjazd" | "inne"
    adres: str
    od: date | None = None
    do: date | None = None


@dataclass
class Obowiazek:
    id: int
    nazwa: str
    rodzaj: str  # "sprzątanie" | "pranie" | "śmieci" | ...
    co_ile_dni: int
    ostatnio: date
    pokoj: str = ""

    @property
    def nastepny(self) -> date:
        return self.ostatnio + timedelta(days=self.co_ile_dni)

    @property
    def zalegly(self) -> bool:
        return self.nastepny < timezone.localdate()


@dataclass
class UrzadzenieSieci:
    id: int
    nazwa: str
    typ: str  # "router" | "Wi-Fi" | "NAS" | "switch"
    adres_ip: str
    status: str  # "ok" | "uwaga" | "blad"
    uwagi: str = ""


@dataclass
class UrzadzenieSmart:
    id: int
    nazwa: str
    pokoj: str
    rodzaj: str
    status: str  # "ok" | "uwaga" | "blad"
    elektronika_id: int | None = None  # karta urządzenia w module elektronika


@dataclass
class PozycjaDashboardu:
    modul: str  # app_name modułu, do którego prowadzi link
    tytul: str
    szczegol: str
    pilne: bool = False


# TODO(backend): lokalizacja bazowa użytkownika (adres, strefa, domyślne miejsce wydarzeń kalendarza).
def get_base_location() -> LokalizacjaBazowa:
    return LokalizacjaBazowa(
        "ul. Przykładowa 1/2, 00-001 Warszawa", "Europe/Warsaw", "Dom: ul. Przykładowa 1, Warszawa"
    )


# TODO(backend): inne miejsca pobytu (praca, uczelnia, wyjazdy).
def get_other_places() -> list[MiejscePobytu]:
    dzis = timezone.localdate()
    return [
        MiejscePobytu(1, "Biuro R2M", "praca", "ul. Biurowa 10, Warszawa"),
        MiejscePobytu(2, "Uczelnia (studia zaoczne)", "uczelnia", "ul. Akademicka 5, Warszawa"),
        MiejscePobytu(3, "Kraków (wyjazd)", "wyjazd", "Hotel Wawel, Kraków", dzis + timedelta(days=11), dzis + timedelta(days=13)),
    ]


# TODO(backend): obowiązki domowe z terminami (powiązane z rzeczami okresowymi).
def get_chores() -> list[Obowiazek]:
    dzis = timezone.localdate()
    return [
        Obowiazek(1, "Odkurzanie", "sprzątanie", 7, dzis - timedelta(days=8), "całe mieszkanie"),
        Obowiazek(2, "Pranie ręczników", "pranie", 7, dzis - timedelta(days=3), "łazienka"),
        Obowiazek(3, "Wyniesienie śmieci (segregacja)", "śmieci", 3, dzis - timedelta(days=3), "kuchnia"),
        Obowiazek(4, "Mycie lodówki", "sprzątanie", 30, dzis - timedelta(days=12), "kuchnia"),
        Obowiazek(5, "Zmiana pościeli", "pranie", 14, dzis - timedelta(days=15), "sypialnia"),
    ]


# TODO(backend): urządzenia sieci domowej (router, Wi-Fi, NAS). Bez haseł i kluczy.
def get_network_devices() -> list[UrzadzenieSieci]:
    return [
        UrzadzenieSieci(1, "Router główny", "router", "192.168.1.1", "ok", "Firmware aktualny"),
        UrzadzenieSieci(2, "Punkt dostępowy Wi-Fi (salon)", "Wi-Fi", "192.168.1.2", "ok"),
        UrzadzenieSieci(3, "NAS (kopie zdjęć)", "NAS", "192.168.1.10", "uwaga", "Dysk 2: ostrzeżenie SMART"),
        UrzadzenieSieci(4, "Switch gabinet", "switch", "192.168.1.3", "ok"),
    ]


# TODO(backend): urządzenia smart z ich stanem.
def get_smart_devices() -> list[UrzadzenieSmart]:
    return [
        UrzadzenieSmart(1, "Termostat", "salon", "ogrzewanie", "ok", 4),
        UrzadzenieSmart(2, "Czujnik zalania", "łazienka", "czujnik", "ok"),
        UrzadzenieSmart(3, "Gniazdko smart (pralka)", "łazienka", "gniazdko", "uwaga"),
        UrzadzenieSmart(4, "Kamera wejście", "przedpokój", "kamera", "blad"),
    ]


# TODO(backend): kontakty serwis / administracja (KONTAKT; tylko potrzebne pola).
def get_service_contacts():
    return wspolne_mock.get_contacts("serwis") + wspolne_mock.get_contacts("administracja")


# TODO(backend): skrót „dziś w domu” z innych modułów (kalendarz, jedzenie, obowiązki, urządzenia).
def get_today_dashboard() -> list[PozycjaDashboardu]:
    zalegle = [o for o in get_chores() if o.zalegly]
    return [
        PozycjaDashboardu("kalendarz", "Dziś w kalendarzu", "2 wydarzenia, najbliższe 18:00 Spotkanie z Anną"),
        PozycjaDashboardu("jedzenie", "Obiad", "Kurczak z ryżem i warzywami (plan posiłków)"),
        PozycjaDashboardu("homebase", "Obowiązki zaległe", f"{len(zalegle)}: " + ", ".join(o.nazwa for o in zalegle), bool(zalegle)),
        PozycjaDashboardu("homebase", "Urządzenia", "Kamera wejście: brak połączenia", True),
        PozycjaDashboardu("rzeczy_okresowe", "Rzeczy okresowe", "Lek: dawka wieczorna"),
    ]


def get_locations():
    """Struktura dom › pokój › szafa › półka (wspólna z magazynem)."""
    # TODO(backend): wspolne.mock.get_locations()
    return wspolne_mock.get_locations()
