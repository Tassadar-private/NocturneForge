"""Dane przykładowe modułu praca.

Encje (sekcja „baza danych”): APLIKACJA (kopia ogłoszenia, widełki, podana kwota, status), WERSJA_CV, ETAP;
rekruter → wspolne.KONTAKT. Dodatkowo R2M (administracja IT): obszary, zgłoszenia, runbooki.

Wyliczenia wynagrodzeń są UPROSZCZONE (przybliżone stawki, bez progów i ulg) — backend ma je zastąpić.
Każda funkcja publiczna = jedno miejsce do zastąpienia przez backend (BACKEND_TODO.md).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.utils import timezone

from wspolne import mock as wspolne_mock
from wspolne.mock import Kontakt

FORMY_UMOWY = {"UoP": "umowa o pracę", "B2B": "B2B (ryczałt 12%)", "zlecenie": "umowa zlecenie"}
STATUSY_APLIKACJI = {
    "wyslana": "wysłana", "etapy": "w trakcie", "oferta": "oferta", "odmowa": "odmowa", "przyjeta": "przyjęta",
}


@dataclass
class ObszarR2M:
    slug: str
    nazwa: str
    opis: str


@dataclass
class Runbook:
    id: int
    tytul: str
    obszar: str
    incydent: str
    kroki: list[str]
    aktualizacja: date


@dataclass
class Zgloszenie:
    id: int
    obszar: str
    tytul: str
    zglaszajacy: str  # tylko imię i inicjał
    priorytet: str  # "niski" | "normalny" | "wysoki"
    status: str  # "nowe" | "w_trakcie" | "zrobione"
    data: datetime
    runbook_id: int | None = None


@dataclass
class Kurs:
    id: int
    nazwa: str
    rodzaj: str  # "certyfikat" | "kurs"
    status: str  # "planowany" | "w_trakcie" | "zrobione"
    postep: int


@dataclass
class WersjaCV:
    id: int
    nazwa: str
    plik: str
    data: date
    typ_stanowiska: str
    jezyk: str  # "PL" | "EN"


@dataclass
class Etap:
    data: date
    nazwa: str
    notatka: str = ""


@dataclass
class Aplikacja:
    id: int
    firma: str
    stanowisko: str
    data: date
    status: str  # klucz z STATUSY_APLIKACJI
    wersja_cv_id: int
    list_motywacyjny: str  # nazwa pliku albo ""
    ogloszenie_tresc: str
    ogloszenie_link: str
    ogloszenie_zrzut: str  # plik zrzutu strony
    rekruter: Kontakt | None
    widelki_od: Decimal | None
    widelki_do: Decimal | None
    podana_kwota: Decimal | None
    umowa: str
    historia: list[Etap] = field(default_factory=list)


@dataclass
class WidelkiRynkowe:
    stanowisko: str
    poziom: str
    p25: Decimal
    mediana: Decimal
    p75: Decimal
    zrodlo: str  # "raport płacowy" | "zebrane ogłoszenia"


@dataclass
class MojeMinimum:
    koszty_zycia: Decimal  # miesięcznie
    obecne_netto: Decimal
    bufor_procent: int = 15


# ---------------------------------------------------------------- R2M

# TODO(backend): obszary administracji IT w R2M (stała lista albo konfiguracja).
def get_areas() -> list[ObszarR2M]:
    return [
        ObszarR2M("sprzet", "Sprzęt", "Zakup i konfiguracja"),
        ObszarR2M("systemy", "Systemy i oprogramowanie", "Instalacja, aktualizacje"),
        ObszarR2M("siec", "Sieć", "Switch, Wi-Fi, VPN"),
        ObszarR2M("security", "Security i backupy", "Kopie, antywirus, polityki"),
        ObszarR2M("wsparcie", "Wsparcie użytkowników", "Zgłoszenia"),
        ObszarR2M("dostepy", "Zarządzanie dostępami", "Konta, uprawnienia"),
    ]


def get_area(slug: str) -> ObszarR2M | None:
    # TODO(backend): jeden obszar po slug.
    return next((a for a in get_areas() if a.slug == slug), None)


def _zgloszenia() -> list[Zgloszenie]:
    t = timezone.localtime()
    return [
        Zgloszenie(1, "wsparcie", "Drukarka w recepcji nie drukuje", "Kasia M.", "normalny", "w_trakcie", t - timedelta(hours=3), 1),
        Zgloszenie(2, "dostepy", "Nowy pracownik: konto + VPN", "Tomek W.", "wysoki", "nowe", t - timedelta(hours=1), 2),
        Zgloszenie(3, "systemy", "Aktualizacja Office na 5 stanowiskach", "—", "niski", "nowe", t - timedelta(days=1)),
        Zgloszenie(4, "siec", "Słaby zasięg Wi-Fi w sali B", "Ola K.", "normalny", "zrobione", t - timedelta(days=3), 3),
        Zgloszenie(5, "security", "Backup NAS — błąd w nocy", "agent", "wysoki", "w_trakcie", t - timedelta(hours=9), 4),
        Zgloszenie(6, "sprzet", "Zakup 2 laptopów dla działu", "Szef", "normalny", "nowe", t - timedelta(days=2)),
    ]


# TODO(backend): zgłoszenia R2M, opcjonalnie z obszaru.
def get_tickets(obszar: str | None = None) -> list[Zgloszenie]:
    return [z for z in _zgloszenia() if obszar is None or z.obszar == obszar]


def get_ticket(id: int) -> Zgloszenie | None:
    # TODO(backend): jedno zgłoszenie po id.
    return next((z for z in _zgloszenia() if z.id == id), None)


def _runbooki() -> list[Runbook]:
    d = timezone.localdate()
    return [
        Runbook(1, "Drukarka sieciowa nie drukuje", "wsparcie", "Zadania stoją w kolejce",
                ["Sprawdź ping do drukarki", "Wyczyść kolejkę spoolera", "Restart usługi Bufor wydruku", "Test wydruku"], d - timedelta(days=40)),
        Runbook(2, "Onboarding: konto i VPN", "dostepy", "Nowy pracownik",
                ["Konto w AD z grupami działu", "Licencja M365", "Profil VPN + MFA", "Przekazanie haseł tymczasowych"], d - timedelta(days=12)),
        Runbook(3, "Słaby zasięg Wi-Fi", "siec", "Skargi na zasięg",
                ["Pomiar sygnału", "Zmiana kanału", "Dodatkowy AP"], d - timedelta(days=3)),
        Runbook(4, "Nieudany backup NAS", "security", "Alert z nocnego zadania",
                ["Log zadania", "Miejsce na dysku docelowym", "Ręczne uruchomienie", "Test odtwarzania pliku"], d - timedelta(days=60)),
    ]


# TODO(backend): runbooki (incydent → instrukcja); źródło dla modułu Wiedza.
def get_runbooks() -> list[Runbook]:
    return _runbooki()


def get_runbook(id: int) -> Runbook | None:
    # TODO(backend): jeden runbook po id.
    return next((r for r in _runbooki() if r.id == id), None)


# TODO(backend): certyfikaty i kursy w toku (szczegóły w module Wiedza).
def get_courses() -> list[Kurs]:
    return [
        Kurs(1, "AWS Solutions Architect Associate", "certyfikat", "w_trakcie", 55),
        Kurs(2, "CKA — Certified Kubernetes Administrator", "certyfikat", "planowany", 0),
        Kurs(3, "Terraform: Up & Running (kurs)", "kurs", "w_trakcie", 30),
        Kurs(4, "ITIL 4 Foundation", "certyfikat", "zrobione", 100),
    ]


# ---------------------------------------------------------------- szukanie pracy

# TODO(backend): wersje CV (WERSJA_CV).
def get_cv_versions() -> list[WersjaCV]:
    d = timezone.localdate()
    return [
        WersjaCV(1, "DevOps PL v4", "cv_devops_pl_v4.pdf", d - timedelta(days=10), "DevOps / SRE", "PL"),
        WersjaCV(2, "Cloud EN v2", "cv_cloud_en_v2.pdf", d - timedelta(days=30), "Cloud Engineer", "EN"),
        WersjaCV(3, "Admin PL v3", "cv_admin_pl_v3.pdf", d - timedelta(days=90), "Administrator systemów", "PL"),
    ]


def _aplikacje() -> list[Aplikacja]:
    d = timezone.localdate()
    k = {x.id: x for x in wspolne_mock.get_contacts()}
    return [
        Aplikacja(1, "Fintech S.A.", "Cloud Engineer (AWS)", d - timedelta(days=14), "etapy", 2, "list_fintech.pdf",
                  "Szukamy Cloud Engineera z doświadczeniem w AWS (EC2, VPC, IAM), Terraform, CI/CD…",
                  "https://example.com/oferta/2", "zrzut_oferta_2.png", k.get(4),
                  Decimal("16000"), Decimal("21000"), Decimal("18500"), "B2B",
                  [Etap(d - timedelta(days=14), "Wysłano CV"), Etap(d - timedelta(days=7), "Rozmowa HR", "Pytali o widełki"),
                   Etap(d + timedelta(days=2), "Rozmowa techniczna (zaplanowana)")]),
        Aplikacja(2, "CloudOps Sp. z o.o.", "Junior DevOps Engineer", d - timedelta(days=9), "wyslana", 1, "",
                  "Junior DevOps: Linux, Docker, podstawy AWS, chęć nauki Terraform.",
                  "https://example.com/oferta/1", "zrzut_oferta_1.png", None,
                  Decimal("9000"), Decimal("13000"), Decimal("12000"), "UoP", [Etap(d - timedelta(days=9), "Wysłano CV")]),
        Aplikacja(3, "Szpital Miejski", "Administrator systemów", d - timedelta(days=20), "oferta", 3, "",
                  "Administrator Windows/Linux, sieci, wsparcie użytkowników.", "", "", None,
                  Decimal("8000"), Decimal("10000"), Decimal("9500"), "UoP",
                  [Etap(d - timedelta(days=20), "Wysłano CV"), Etap(d - timedelta(days=10), "Rozmowa"),
                   Etap(d - timedelta(days=3), "Oferta 9 500 zł brutto")]),
        Aplikacja(4, "Agencja Z", "SRE (freelance)", d - timedelta(days=25), "odmowa", 2, "",
                  "SRE na 3 miesiące, Kubernetes w produkcji.", "", "", None,
                  Decimal("140"), Decimal("180"), Decimal("160"), "B2B",
                  [Etap(d - timedelta(days=15), "Zadanie rekrutacyjne"), Etap(d - timedelta(days=12), "Odmowa: brak K8s w produkcji")]),
    ]


# TODO(backend): zapisane aplikacje (APLIKACJA), opcjonalnie po statusie.
def get_applications(status: str | None = None) -> list[Aplikacja]:
    return [a for a in _aplikacje() if status is None or a.status == status]


def get_application(id: int) -> Aplikacja | None:
    # TODO(backend): jedna aplikacja po id (karta: CV, kopia ogłoszenia, firma i kontakt, status i historia, pieniądze).
    return next((a for a in _aplikacje() if a.id == id), None)


def get_cv_version(id: int) -> WersjaCV | None:
    # TODO(backend): jedna wersja CV po id.
    return next((c for c in get_cv_versions() if c.id == id), None)


# TODO(backend): widełki rynkowe z raportów płacowych i z zebranych ogłoszeń (oraz z podanych kwot w aplikacjach).
def get_market_ranges(stanowisko: str | None = None) -> list[WidelkiRynkowe]:
    dane = [
        WidelkiRynkowe("DevOps Engineer", "junior", Decimal("8000"), Decimal("10500"), Decimal("13000"), "zebrane ogłoszenia"),
        WidelkiRynkowe("DevOps Engineer", "mid", Decimal("14000"), Decimal("17500"), Decimal("21000"), "raport płacowy"),
        WidelkiRynkowe("Cloud Engineer", "mid", Decimal("15000"), Decimal("18500"), Decimal("23000"), "raport płacowy"),
        WidelkiRynkowe("Administrator systemów", "mid", Decimal("8000"), Decimal("9500"), Decimal("11500"), "zebrane ogłoszenia"),
    ]
    return [w for w in dane if stanowisko is None or w.stanowisko == stanowisko]


# TODO(backend): moje minimum (koszty życia z modułu Finanse, obecne zarobki).
def get_my_minimum() -> MojeMinimum:
    return MojeMinimum(Decimal("5200"), Decimal("6100"))


_STAWKI = {  # UPROSZCZONE współczynniki netto/brutto (bez progów, ulg, PPK)
    "UoP": Decimal("0.71"),
    "zlecenie": Decimal("0.77"),
}
_B2B_ZUS = Decimal("1773")  # uproszczony pełny ZUS + zdrowotna
_B2B_RYCZALT = Decimal("0.12")


def _zaokr(x: Decimal) -> Decimal:
    return x.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


# TODO(backend): netto na rękę z brutto (UoP/zlecenie) lub z kwoty netto faktury (B2B). Uproszczone.
def net_from_gross(brutto: Decimal, forma: str) -> Decimal:
    if forma == "B2B":
        return _zaokr(brutto - brutto * _B2B_RYCZALT - _B2B_ZUS)
    return _zaokr(brutto * _STAWKI.get(forma, _STAWKI["UoP"]))


# TODO(backend): brutto potrzebne do uzyskania zadanego netto. Uproszczone (odwrotność net_from_gross).
def gross_for_net(netto: Decimal, forma: str) -> Decimal:
    if forma == "B2B":
        return _zaokr((netto + _B2B_ZUS) / (1 - _B2B_RYCZALT))
    return _zaokr(netto / _STAWKI.get(forma, _STAWKI["UoP"]))


# TODO(backend): kwota docelowa: max(minimum z buforem, mediana rynku) przeliczona dla formy umowy. Uproszczone.
def target_salary(minimum: MojeMinimum, mediana_brutto_uop: Decimal, forma: str, oczekiwane_netto: Decimal | None = None) -> dict:
    min_netto = _zaokr(minimum.koszty_zycia * (1 + Decimal(minimum.bufor_procent) / 100))
    rynek_netto = net_from_gross(mediana_brutto_uop, "UoP")
    cel_netto = max(min_netto, rynek_netto, oczekiwane_netto or Decimal(0), minimum.obecne_netto)
    brutto = gross_for_net(cel_netto, forma)
    return {
        "min_netto": min_netto,
        "rynek_netto": rynek_netto,
        "cel_netto": cel_netto,
        "cel_brutto": brutto,
        "porownanie": [(f, FORMY_UMOWY[f], gross_for_net(cel_netto, f), cel_netto) for f in FORMY_UMOWY],
    }


# TODO(backend): kwota startowa do negocjacji (domyślnie +10% ponad docelową, zaokrąglona do 500). Uproszczone.
def opening_amount(cel_brutto: Decimal, narzut_procent: int = 10) -> Decimal:
    x = cel_brutto * (1 + Decimal(narzut_procent) / 100)
    return (x / 500).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * 500
