"""Dane przykładowe modułu wiedza (program nauki IT).

Encje (docs/ekrany_modulow.md, „baza danych”): SCIEZKA, CERTYFIKAT, ZAGADNIENIE (samoocena), SESJA, MATERIAL.
Dodatkowo (z diagramu WIEDZA): mapa umiejętności, platformy ćwiczeń, homelab, runbooki.

Każda funkcja publiczna = jedno miejsce do zastąpienia przez backend (BACKEND_TODO.md).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from django.utils import timezone

STATUSY_CERT = {
    "planowany": "planowany",
    "w_nauce": "w nauce",
    "zarejestrowany": "zarejestrowany",
    "zdany": "zdany",
    "niezdany": "niezdany",
}


@dataclass
class Sciezka:
    slug: str
    nazwa: str
    opis: str
    postep: int  # %


@dataclass
class Certyfikat:
    slug: str
    nazwa: str
    dostawca: str
    sciezka: str
    wersja_egzaminu: str
    status: str  # klucz z STATUSY_CERT
    prog_zdania: int = 70  # %
    wersja_wycofywana: date | None = None  # wersja wkrótce wycofywana → alert
    nowa_wersja: str = ""
    data_egzaminu: datetime | None = None
    wynik: int | None = None  # %
    termin_poprawki: date | None = None
    wazny_do: date | None = None
    link_odznaki: str = ""
    reguly_odnowienia: str = ""


@dataclass
class Zagadnienie:
    id: int
    cert: str
    dzial: str
    nazwa: str
    samoocena: int  # 1–5


@dataclass
class Material:
    id: int
    zagadnienie_id: int
    typ: str  # "kurs" | "lab" | "ksiazka" | "fiszki" | "dokumentacja"
    tytul: str
    url: str = ""


@dataclass
class Sesja:
    id: int
    cert: str
    start: datetime
    koniec: datetime
    temat: str
    zrobiona: bool = False


@dataclass
class WynikDzialu:
    dzial: str
    wynik: int  # %
    prog: int


@dataclass
class Umiejetnosc:
    nazwa: str
    obszar: str
    poziom: int  # 1–5
    dowody: list[str] = field(default_factory=list)


@dataclass
class Platforma:
    nazwa: str
    typ: str  # "CTF" | "wargames" | "laby"
    postep: str
    url: str


@dataclass
class ProjektHomelab:
    nazwa: str
    opis: str
    status: str  # "dziala" | "w_budowie" | "planowany"
    umiejetnosci: list[str] = field(default_factory=list)


@dataclass
class Runbook:
    id: int
    tytul: str
    incydent: str
    kroki: list[str]
    data: date
    zrodlo: str = "praca"  # „Wiedza z pracy: incydent → runbook”


def _dzis() -> date:
    return timezone.localdate()


def _cert() -> list[Certyfikat]:
    d = _dzis()
    return [
        Certyfikat("ccna", "Cisco CCNA", "Cisco", "sieci", "200-301 v1.1", "w_nauce", 82,
                   wersja_wycofywana=d + timedelta(days=75), nowa_wersja="200-301 v2.0"),
        Certyfikat("lpic1", "LPIC-1", "LPI", "linux", "101-500 / 102-500 v5", "zdany", 63,
                   data_egzaminu=timezone.make_aware(datetime(2026, 6, 12, 10)), wynik=78,
                   wazny_do=date(2031, 6, 12), link_odznaki="https://www.credly.com/badges/przyklad",
                   reguly_odnowienia="Ważny 5 lat; odnowienie przez zdanie egzaminu wyższego poziomu (LPIC-2)."),
        Certyfikat("secplus", "CompTIA Security+", "CompTIA", "bezpieczenstwo", "SY0-701", "planowany", 75),
        Certyfikat("az104", "Azure Administrator (AZ-104)", "Microsoft", "chmura", "AZ-104", "niezdany", 70,
                   data_egzaminu=timezone.make_aware(datetime(2026, 11, 20, 9)), wynik=64,
                   termin_poprawki=d + timedelta(days=24)),
        Certyfikat("rhce", "Red Hat RHCE (EX294)", "Red Hat", "automatyzacja", "EX294 (RHEL 9)", "zarejestrowany", 70,
                   data_egzaminu=timezone.make_aware(datetime.combine(d + timedelta(days=40), datetime.min.time()).replace(hour=9))),
    ]


# TODO(backend): ścieżki nauki (SCIEZKA) z postępem.
def get_paths() -> list[Sciezka]:
    return [
        Sciezka("sieci", "Sieci", "Routing, switching, VLAN, IPv6, diagnostyka.", 55),
        Sciezka("linux", "Linux", "Administracja, systemd, shell, uprawnienia.", 80),
        Sciezka("bezpieczenstwo", "Bezpieczeństwo", "Podstawy bezpieczeństwa, hardening, monitoring.", 20),
        Sciezka("chmura", "Chmura", "Azure, GCP: IAM, sieci, maszyny, koszty.", 40),
        Sciezka("automatyzacja", "Automatyzacja", "Ansible, Python, CI.", 35),
    ]


# TODO(backend): jedna ścieżka po slug.
def get_path(slug: str) -> Sciezka | None:
    return next((s for s in get_paths() if s.slug == slug), None)


# TODO(backend): certyfikaty/kursy z katalogu, opcjonalnie dla ścieżki.
def get_certificates(sciezka: str | None = None) -> list[Certyfikat]:
    return [c for c in _cert() if sciezka is None or c.sciezka == sciezka]


# TODO(backend): jeden certyfikat po slug.
def get_certificate(slug: str) -> Certyfikat | None:
    return next((c for c in _cert() if c.slug == slug), None)


# TODO(backend): zakres egzaminu — zagadnienia z samooceną.
def get_topics(cert: str) -> list[Zagadnienie]:
    dane = {
        "ccna": [("Podstawy sieci", "Model OSI i TCP/IP", 4), ("Podstawy sieci", "Adresacja IPv4 i podsieci", 5),
                 ("Dostęp do sieci", "VLAN i trunking", 3), ("Dostęp do sieci", "STP", 2),
                 ("Łączność IP", "OSPFv2", 2), ("Łączność IP", "Routing statyczny", 4),
                 ("Usługi IP", "NAT i DHCP", 3), ("Bezpieczeństwo", "ACL", 2), ("Automatyzacja", "REST API, JSON", 3)],
        "az104": [("Tożsamość", "Entra ID, RBAC", 3), ("Magazyn", "Konta magazynu", 2), ("Compute", "Maszyny wirtualne", 4),
                  ("Sieci", "VNet, NSG", 2), ("Monitoring", "Azure Monitor", 2)],
    }
    wiersze = dane.get(cert, [("Ogólne", "Zakres egzaminu (uzupełnij)", 1), ("Ogólne", "Praktyka", 2)])
    return [Zagadnienie(i + 1, cert, dz, n, s) for i, (dz, n, s) in enumerate(wiersze)]


# TODO(backend): materiały i laby przypięte do zagadnień certyfikatu.
def get_materials(cert: str) -> list[Material]:
    return [
        Material(1, 2, "lab", "Subnetting — 50 zadań", "https://example.com/subnetting"),
        Material(2, 4, "kurs", "STP od podstaw (wideo)"),
        Material(3, 5, "lab", "OSPF single area w Packet Tracer"),
        Material(4, 5, "fiszki", "OSPF: typy LSA (fiszki)"),
        Material(5, 8, "dokumentacja", "Konfiguracja ACL — dokumentacja Cisco"),
        Material(6, 3, "ksiazka", "CCNA Official Cert Guide, rozdz. 8"),
    ]


# TODO(backend): sesje nauki (bloki w kalendarzu) dla certyfikatu.
def get_sessions(cert: str) -> list[Sesja]:
    t = timezone.localtime().replace(minute=0, second=0, microsecond=0)
    return [
        Sesja(1, cert, t - timedelta(days=3, hours=2), t - timedelta(days=3), "VLAN i trunking", True),
        Sesja(2, cert, t + timedelta(days=1, hours=3), t + timedelta(days=1, hours=5), "OSPFv2"),
        Sesja(3, cert, t + timedelta(days=4, hours=3), t + timedelta(days=4, hours=5), "ACL + egzamin próbny"),
    ]


# TODO(backend): wyniki ostatniego egzaminu próbnego per dział.
def get_mock_exam_results(cert: str) -> list[WynikDzialu]:
    c = get_certificate(cert)
    prog = c.prog_zdania if c else 70
    if cert == "ccna":
        return [WynikDzialu("Podstawy sieci", 88, prog), WynikDzialu("Dostęp do sieci", 71, prog),
                WynikDzialu("Łączność IP", 64, prog), WynikDzialu("Usługi IP", 85, prog),
                WynikDzialu("Bezpieczeństwo", 60, prog), WynikDzialu("Automatyzacja", 90, prog)]
    if cert == "rhce":
        return [WynikDzialu("Playbooki", 90, prog), WynikDzialu("Role", 85, prog), WynikDzialu("Zmienne i szablony", 80, prog)]
    return []


# TODO(backend): mapa umiejętności (poziom 1–5, dowody: certyfikaty, projekty, runbooki).
def get_skill_map() -> list[Umiejetnosc]:
    return [
        Umiejetnosc("Linux — administracja", "Linux", 4, ["LPIC-1", "VPS NocturneForge"]),
        Umiejetnosc("Routing i switching", "Sieci", 3, ["Laby CCNA"]),
        Umiejetnosc("Ansible", "Automatyzacja", 3, ["Homelab: provisioning VPS"]),
        Umiejetnosc("Azure", "Chmura", 2, ["AZ-104 (niezdany, 64%)"]),
        Umiejetnosc("Bezpieczeństwo — podstawy", "Bezpieczeństwo", 2, ["CTF: 12 zadań"]),
        Umiejetnosc("Python", "Automatyzacja", 3, ["Agenci NocturneForge"]),
        Umiejetnosc("Wsparcie użytkowników", "Praca", 4, ["Runbooki R2M"]),
    ]


# TODO(backend): platformy ćwiczeń (CTF, wargames, laby) z postępem.
def get_practice_platforms() -> list[Platforma]:
    return [
        Platforma("OverTheWire: Bandit", "wargames", "poziom 18/34", "https://overthewire.org/wargames/bandit/"),
        Platforma("TryHackMe", "laby", "23 pokoje", "https://tryhackme.com/"),
        Platforma("picoCTF", "CTF", "12 zadań", "https://picoctf.org/"),
        Platforma("Packet Tracer — laby CCNA", "laby", "14/40", ""),
    ]


# TODO(backend): projekty homelab (VPS jako poligon).
def get_homelab_projects() -> list[ProjektHomelab]:
    return [
        ProjektHomelab("VPS NocturneForge", "Docker Compose, Caddy, PostgreSQL, kopie 3-2-1.", "w_budowie",
                       ["Linux", "Docker", "Security"]),
        ProjektHomelab("Monitoring (Prometheus + Grafana)", "Metryki VPS i alerty na telefon.", "planowany",
                       ["Monitoring"]),
        ProjektHomelab("Ansible: provisioning", "Playbook stawiający VPS od zera.", "dziala", ["Ansible", "Automatyzacja"]),
        ProjektHomelab("VPN WireGuard", "Dostęp SSH tylko przez VPN.", "planowany", ["Sieci", "Security"]),
    ]


def _runbooki() -> list[Runbook]:
    d = _dzis()
    return [
        Runbook(1, "Drukarka sieciowa nie drukuje", "Zgłoszenie użytkownika, R2M",
                ["Sprawdź kolejkę wydruku", "Ping drukarki", "Restart usługi bufora", "Ponowne dodanie drukarki"], d - timedelta(days=12)),
        Runbook(2, "Użytkownik zablokował konto", "Zbyt wiele prób logowania",
                ["Zweryfikuj tożsamość", "Odblokuj konto w AD", "Wymuś zmianę hasła", "Wpis w zgłoszeniu"], d - timedelta(days=40)),
        Runbook(3, "Brak miejsca na dysku VPS", "Alert monitoringu",
                ["df -h, du -sh /var/*", "Wyczyść stare obrazy Dockera", "Sprawdź rotację logów"], d - timedelta(days=3), "homelab"),
    ]


# TODO(backend): runbooki (incydent → instrukcja).
def get_runbooks() -> list[Runbook]:
    return _runbooki()


# TODO(backend): jeden runbook po id.
def get_runbook(id: int) -> Runbook | None:
    return next((r for r in _runbooki() if r.id == id), None)


# ---------------------------------------------------------------------------
# Widok gościa (moduł do przyznania): portfolio zdanych certyfikatów.
# Bez wyniku punktowego, materiałów, samooceny, sesji i planu nauki.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class CertyfikatGoscia:
    slug: str
    nazwa: str
    dostawca: str
    egzamin: str
    zdany: date | None
    wazny_do: date | None
    link_odznaki: str


def _dla_goscia(c: Certyfikat) -> CertyfikatGoscia:
    zdany = c.data_egzaminu.date() if c.data_egzaminu else None
    return CertyfikatGoscia(c.slug, c.nazwa, c.dostawca, c.wersja_egzaminu, zdany, c.wazny_do, c.link_odznaki)


# TODO(backend): portfolio dla gościa — tylko certyfikaty o statusie „zdany”.
def get_certificate_portfolio() -> list[CertyfikatGoscia]:
    return [_dla_goscia(c) for c in _cert() if c.status == "zdany"]


# TODO(backend): jeden certyfikat z portfolio (None, gdy brak lub niezdany).
def get_portfolio_certificate(slug: str) -> CertyfikatGoscia | None:
    return next((c for c in get_certificate_portfolio() if c.slug == slug), None)
