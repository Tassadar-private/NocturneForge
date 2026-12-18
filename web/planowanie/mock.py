"""Dane przykładowe modułu planowanie (strona diagramu „Praca_i_planowanie”).

Planowanie: CEL (rok › kwartał › miesiąc), ZADANIE, INBOX, PRZEGLĄD TYGODNIA.
Kariera: CEL_ZAWODOWY, DOKUMENT (CV PL/EN, portfolio, GitHub, LinkedIn), OFERTA (ze skryptów
i innych źródeł), REKRUTACJA (aplikacja wysłana → odpowiedź → etapy → oferta → negocjacje → decyzja),
ETAP. Rekruter → wspolne.KONTAKT.

Każda funkcja publiczna = jedno miejsce do zastąpienia przez backend (BACKEND_TODO.md).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal

from django.utils import timezone

from wspolne import mock as wspolne_mock
from wspolne.mock import Kontakt

POZIOMY_CELOW = {"rok": "Cele roczne", "kwartal": "Cele kwartalne", "miesiac": "Cele miesięczne"}
PRIORYTETY = {
    "dzis": "Dziś (pilne i ważne)",
    "tydzien": "Plan tygodnia (ważne)",
    "kiedys": "Kiedyś / może (niepilne)",
    "usun": "Usuń (nieważne)",
}
ZRODLA_OFERT = {
    "skrypt": "Skrypty: portale IT, LinkedIn",
    "polecenie": "Polecenie",
    "networking": "Networking",
    "wydarzenie": "Wydarzenie",
    "staz": "Staż",
    "freelance": "Zlecenie freelance",
}
STATUSY_REKRUTACJI = {
    "wyslana": "wysłana",
    "brak_odpowiedzi": "brak odpowiedzi (follow-up)",
    "etapy": "etapy rekrutacji",
    "oferta": "oferta",
    "negocjacje": "negocjacje",
    "przyjeta": "przyjęta",
    "odrzucona_przeze_mnie": "odrzucona przeze mnie",
    "odmowa": "odmowa",
}


@dataclass
class Cel:
    id: int
    poziom: str  # "rok" | "kwartal" | "miesiac"
    tytul: str
    okres: str  # np. "2027", "2027-Q1", "2027-01"
    postep: int  # 0–100
    rodzic_id: int | None = None
    miernik: str = ""


@dataclass
class Zadanie:
    id: int
    tytul: str
    termin: date | None
    czas_min: int
    projekt: str
    priorytet: str  # klucz z PRIORYTETY
    zrobione: bool = False
    blok_w_kalendarzu: bool = False


@dataclass
class PozycjaInbox:
    id: int
    tekst: str
    dodano: datetime
    zrodlo: str  # "ręcznie" | "mail" | "telefon" | "agent"


@dataclass
class PrzegladTygodnia:
    od: date
    do: date
    zrobione: list[Zadanie]
    niezrobione: list[Zadanie]
    notatka: str = ""


@dataclass
class CelZawodowy:
    stanowisko: str
    branza: str
    widelki_od: Decimal
    widelki_do: Decimal
    tryb: str  # "zdalnie" | "hybrydowo" | "stacjonarnie"
    termin: date | None = None


@dataclass
class DokumentKariery:
    id: int
    nazwa: str
    typ: str  # "CV PL" | "CV EN" | "portfolio" | "GitHub" | "LinkedIn"
    link: str
    aktualizacja: date


@dataclass
class Wymaganie:
    umiejetnosc: str
    mam: bool
    poziom: int = 0  # 1–5 z mapy umiejętności (WIEDZA)


@dataclass
class Oferta:
    id: int
    stanowisko: str
    firma: str
    zrodlo: str  # klucz z ZRODLA_OFERT
    link: str
    widelki_od: Decimal | None
    widelki_do: Decimal | None
    lokalizacja: str
    umowa: str  # "UoP" | "B2B" | "zlecenie"
    wymagania: list[Wymaganie] = field(default_factory=list)
    dodano: date | None = None
    status: str = "nowa"  # "nowa" | "odrzucona" | "aplikowano"
    powod_odrzucenia: str = ""


@dataclass
class Etap:
    nazwa: str  # "rozmowa HR" | "techniczna" | "zadanie rekrutacyjne" | ...
    data: datetime | None
    wynik: str = ""  # "" | "pozytywny" | "negatywny"
    notatka: str = ""


@dataclass
class Rekrutacja:
    id: int
    oferta_id: int
    stanowisko: str
    firma: str
    wyslano: date
    status: str  # klucz z STATUSY_REKRUTACJI
    kontakt: Kontakt | None
    wersja_cv: str
    etapy: list[Etap] = field(default_factory=list)
    followup: date | None = None
    notatka_odmowy: str = ""
    oferta_kwota: Decimal | None = None


def _dzis() -> date:
    return timezone.localdate()


# TODO(backend): cele (CEL) — wszystkie albo z jednego poziomu; rodzic_id wiąże rok › kwartał › miesiąc.
def get_goals(poziom: str | None = None) -> list[Cel]:
    cele = [
        Cel(1, "rok", "Zmiana pracy na stanowisko DevOps / Cloud", "2027", 20, miernik="podpisana umowa"),
        Cel(2, "rok", "Certyfikat AWS SAA i CKA", "2027", 35, miernik="2 certyfikaty"),
        Cel(3, "rok", "Odłożyć 40 000 zł na wkład własny", "2027", 45, miernik="saldo konta celu"),
        Cel(4, "kwartal", "Portfolio: 3 projekty homelab na GitHubie", "2027-Q1", 30, 1),
        Cel(5, "kwartal", "Zdać AWS SAA", "2027-Q1", 50, 2),
        Cel(6, "kwartal", "Wysłać 20 aplikacji", "2027-Q1", 10, 1),
        Cel(7, "miesiac", "Projekt: monitoring VPS (Prometheus + Grafana)", "2027-01", 60, 4),
        Cel(8, "miesiac", "2 egzaminy próbne SAA powyżej 75%", "2027-01", 50, 5),
        Cel(9, "miesiac", "5 aplikacji + dopasowane CV", "2027-01", 20, 6),
    ]
    return [c for c in cele if poziom is None or c.poziom == poziom]


# TODO(backend): zadania (ZADANIE), opcjonalnie filtrowane po priorytecie.
def get_tasks(priorytet: str | None = None) -> list[Zadanie]:
    d = _dzis()
    zadania = [
        Zadanie(1, "Dokończyć dashboard Grafany", d, 90, "Homelab", "dzis", blok_w_kalendarzu=True),
        Zadanie(2, "Wysłać CV do Firmy X", d, 30, "Kariera", "dzis"),
        Zadanie(3, "Egzamin próbny SAA #2", d + timedelta(days=2), 120, "Nauka", "tydzien", blok_w_kalendarzu=True),
        Zadanie(4, "Follow-up: rekrutacja CloudOps", d + timedelta(days=1), 15, "Kariera", "tydzien"),
        Zadanie(5, "Przegląd budżetu grudnia", d + timedelta(days=3), 30, "Finanse", "tydzien"),
        Zadanie(6, "Nauczyć się Terraform modules", None, 0, "Nauka", "kiedys"),
        Zadanie(7, "Napisać wpis na blog o homelabie", None, 0, "Kariera", "kiedys"),
        Zadanie(8, "Zaktualizować LinkedIn", d - timedelta(days=1), 20, "Kariera", "dzis", zrobione=True),
    ]
    return [z for z in zadania if priorytet is None or z.priorytet == priorytet]


# TODO(backend): plan tygodnia — zadania z terminem w [pn, nd] pogrupowane po dniach.
def get_week_plan(pn: date) -> list[tuple[date, list[Zadanie]]]:
    zadania = [z for z in get_tasks() if z.termin and pn <= z.termin <= pn + timedelta(days=6)]
    return [(pn + timedelta(days=i), [z for z in zadania if z.termin == pn + timedelta(days=i)]) for i in range(7)]


# TODO(backend): nieprzypisane pozycje skrzynki (INBOX), najnowsze pierwsze.
def get_inbox() -> list[PozycjaInbox]:
    t = timezone.localtime()
    return [
        PozycjaInbox(1, "Zadzwonić do administracji w sprawie licznika", t - timedelta(hours=2), "ręcznie"),
        PozycjaInbox(2, "Meetup DevOps Warszawa — zapisać się?", t - timedelta(hours=5), "mail"),
        PozycjaInbox(3, "Sprawdzić ofertę CloudOps od rekrutera", t - timedelta(days=1), "mail"),
        PozycjaInbox(4, "Pomysł: skrypt do backupu zdjęć", t - timedelta(days=2), "telefon"),
    ]


def get_inbox_item(id: int) -> PozycjaInbox | None:
    # TODO(backend): jedna pozycja inboxu po id.
    return next((p for p in get_inbox() if p.id == id), None)


# TODO(backend): przegląd tygodnia — co zrobione, co do przeniesienia.
def get_week_review(pn: date) -> PrzegladTygodnia:
    wszystkie = [z for z in get_tasks() if z.priorytet in ("dzis", "tydzien")]
    return PrzegladTygodnia(pn, pn + timedelta(days=6), [z for z in wszystkie if z.zrobione],
                            [z for z in wszystkie if not z.zrobione])


# TODO(backend): cel zawodowy (jeden rekord).
def get_career_goal() -> CelZawodowy:
    return CelZawodowy("DevOps / Cloud Engineer (mid)", "IT, SaaS", Decimal("14000"), Decimal("19000"),
                       "hybrydowo", date(_dzis().year + 1, 6, 30))


# TODO(backend): dokumenty kariery (CV PL/EN, portfolio, GitHub, LinkedIn).
def get_career_documents() -> list[DokumentKariery]:
    d = _dzis()
    return [
        DokumentKariery(1, "CV PL — DevOps", "CV PL", "cv_devops_pl_v4.pdf", d - timedelta(days=10)),
        DokumentKariery(2, "CV EN — Cloud", "CV EN", "cv_cloud_en_v2.pdf", d - timedelta(days=30)),
        DokumentKariery(3, "Portfolio homelab", "portfolio", "https://example.com/portfolio", d - timedelta(days=5)),
        DokumentKariery(4, "GitHub", "GitHub", "https://github.com/example", d - timedelta(days=1)),
        DokumentKariery(5, "LinkedIn", "LinkedIn", "https://linkedin.com/in/example", d - timedelta(days=20)),
    ]


def _oferty() -> list[Oferta]:
    d = _dzis()
    return [
        Oferta(1, "Junior DevOps Engineer", "CloudOps Sp. z o.o.", "skrypt", "https://example.com/oferta/1",
               Decimal("9000"), Decimal("13000"), "Warszawa, hybrydowo", "UoP",
               [Wymaganie("Linux", True, 4), Wymaganie("Docker", True, 3), Wymaganie("Terraform", False, 1),
                Wymaganie("AWS", True, 3), Wymaganie("CI/CD", True, 3)], d - timedelta(days=1)),
        Oferta(2, "Cloud Engineer (AWS)", "Fintech S.A.", "skrypt", "https://example.com/oferta/2",
               Decimal("16000"), Decimal("21000"), "zdalnie", "B2B",
               [Wymaganie("AWS", True, 3), Wymaganie("Kubernetes", False, 2), Wymaganie("Python", True, 3),
                Wymaganie("Terraform", False, 1)], d - timedelta(days=2)),
        Oferta(3, "Administrator systemów", "Szpital Miejski", "polecenie", "",
               Decimal("8000"), Decimal("10000"), "Warszawa", "UoP",
               [Wymaganie("Windows Server", True, 3), Wymaganie("Sieci", True, 4)], d - timedelta(days=4)),
        Oferta(4, "Staż DevOps", "Startup Y", "staz", "https://example.com/oferta/4",
               None, None, "Kraków, zdalnie", "zlecenie", [Wymaganie("Linux", True, 4)], d - timedelta(days=6),
               status="odrzucona", powod_odrzucenia="Za niska stawka, staż bez perspektywy etatu"),
        Oferta(5, "SRE (freelance, 3 mies.)", "Agencja Z", "freelance", "",
               Decimal("140"), Decimal("180"), "zdalnie", "B2B",
               [Wymaganie("Prometheus", True, 3), Wymaganie("Kubernetes", False, 2)], d - timedelta(days=3)),
    ]


# TODO(backend): oferty pracy (OFERTA) ze skryptów (worker/integracje/oferty) i z innych źródeł.
def get_offers(zrodlo: str | None = None, status: str | None = None) -> list[Oferta]:
    return [o for o in _oferty() if (zrodlo is None or o.zrodlo == zrodlo) and (status is None or o.status == status)]


# TODO(backend): jedna oferta po id.
def get_offer(id: int) -> Oferta | None:
    return next((o for o in _oferty() if o.id == id), None)


# TODO(backend): ocena oferty — dopasowanie wymagań do mapy umiejętności (WIEDZA) i celu zawodowego. Uproszczone.
def evaluate_offer(oferta: Oferta) -> dict:
    wym = oferta.wymagania
    pokrycie = round(100 * sum(1 for w in wym if w.mam) / len(wym)) if wym else 0
    cel = get_career_goal()
    widelki_ok = bool(oferta.widelki_do and oferta.widelki_do >= cel.widelki_od)
    return {
        "pokrycie": pokrycie,  # % wymagań, które mam
        "braki": [w.umiejetnosc for w in wym if not w.mam],
        "widelki_ok": widelki_ok,
        "rekomendacja": "aplikuj" if pokrycie >= 60 else "rozważ",
    }


def _rekrutacje() -> list[Rekrutacja]:
    d = _dzis()
    t = timezone.localtime()
    rekruterzy = {k.id: k for k in wspolne_mock.get_contacts()}
    return [
        Rekrutacja(1, 1, "Junior DevOps Engineer", "CloudOps Sp. z o.o.", d - timedelta(days=9), "brak_odpowiedzi",
                   rekruterzy.get(4), "CV PL — DevOps", followup=d + timedelta(days=1)),
        Rekrutacja(2, 2, "Cloud Engineer (AWS)", "Fintech S.A.", d - timedelta(days=14), "etapy", rekruterzy.get(4),
                   "CV EN — Cloud",
                   [Etap("rozmowa HR", t - timedelta(days=7), "pozytywny", "Pytania o oczekiwania finansowe"),
                    Etap("rozmowa techniczna", t + timedelta(days=2, hours=3), "", "AWS, Terraform, scenariusz awarii")]),
        Rekrutacja(3, 3, "Administrator systemów", "Szpital Miejski", d - timedelta(days=20), "oferta", None,
                   "CV PL — DevOps", [Etap("rozmowa", t - timedelta(days=10), "pozytywny")],
                   oferta_kwota=Decimal("9500")),
        Rekrutacja(4, 5, "SRE (freelance)", "Agencja Z", d - timedelta(days=25), "odmowa", None, "CV EN — Cloud",
                   [Etap("zadanie rekrutacyjne", t - timedelta(days=15), "negatywny")],
                   notatka_odmowy="Brak doświadczenia z Kubernetes w produkcji"),
        Rekrutacja(5, 1, "Platform Engineer", "Software House Q", d - timedelta(days=2), "wyslana", None, "CV PL — DevOps"),
    ]


# TODO(backend): rekrutacje (wysłane aplikacje i ich przebieg), opcjonalnie po statusie.
def get_recruitments(status: str | None = None) -> list[Rekrutacja]:
    return [r for r in _rekrutacje() if status is None or r.status == status]


# TODO(backend): jedna rekrutacja po id.
def get_recruitment(id: int) -> Rekrutacja | None:
    return next((r for r in _rekrutacje() if r.id == id), None)
