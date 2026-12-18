"""Dane przykładowe modułu nieruchomosc.

Encje z docs/ekrany_modulow.md („baza danych”): MIESZKANIE, NAJEM (czynsz, kaucja, od–do), WPLATA, OFERTA, DZIALKA;
NAJEM.najemca → KONTAKT (wspolne). Dane najemców: tylko potrzebne pola.
Każda funkcja publiczna = jedno miejsce do zastąpienia przez backend (BACKEND_TODO.md).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.utils import timezone

from wspolne import mock as wspolne_mock

D = Decimal


@dataclass
class Mieszkanie:
    id: int
    nazwa: str
    adres: str
    metraz: Decimal
    stan: str  # "dobry" | "do remontu" | "po remoncie"
    obecne: bool = False  # mieszkanie, w którym mieszkam
    wynajete: bool = False


@dataclass
class Najem:
    id: int
    mieszkanie_id: int
    najemca_id: int  # KONTAKT
    czynsz: Decimal
    dzien_platnosci: int
    kaucja: Decimal
    od: date
    do: date
    protokol_zdawczy: str = ""


@dataclass
class Wplata:
    id: int
    najem_id: int
    za_miesiac: date
    kwota: Decimal
    status: str  # "zaplacone" | "zalegle"
    data_wplaty: date | None = None


@dataclass
class Oferta:
    id: int
    tytul: str
    adres: str
    cena: Decimal
    metraz: Decimal
    czynsz_rynkowy: Decimal  # miesięcznie
    koszty_miesieczne: Decimal  # czynsz administracyjny, media po stronie właściciela
    zrodlo: str
    status: str  # "nowa" | "analiza" | "ogledziny" | "odrzucone" | "kupione"
    dodano: date
    powod_odrzucenia: str = ""


@dataclass
class AnalizaOferty:
    cena_za_m2: Decimal
    przychod_roczny: Decimal
    koszty_roczne: Decimal
    zysk_roczny: Decimal
    rentownosc_brutto: Decimal  # %
    rentownosc_netto: Decimal  # %
    zwrot_lat: Decimal
    oplaca_sie: bool
    prog_netto: Decimal


@dataclass
class Dzialka:
    id: int
    lokalizacja: str
    powierzchnia_m2: int
    cena: Decimal
    mpzp: str  # "MPZP: zabudowa jednorodzinna" / "brak MPZP – potrzebne WZ"
    media: list[str]
    dojazd: str
    ksztalt: str
    grunt: str
    zrodlo: str
    status: str  # "nowa" | "analiza" | "pasuje" | "odrzucone"
    powod_odrzucenia: str = ""


@dataclass
class OcenaKryterium:
    kryterium: str
    wartosc: str
    ok: bool


@dataclass
class Usterka:
    id: int
    mieszkanie_id: int
    opis: str
    zgloszono: date
    status: str  # "zgloszone" | "w_naprawie" | "zrobione"
    od_najemcy: bool = False
    kto_naprawia: str = ""
    koszt: Decimal | None = None
    zdjecie: str = ""


@dataclass
class KosztStaly:
    nazwa: str
    kwota: Decimal
    dzien_platnosci: int


@dataclass
class DokumentNieruchomosci:
    nazwa: str
    typ: str  # "umowa" | "ubezpieczenie" | "protokół"
    wazny_do: date | None


@dataclass
class TerminNieruchomosci:
    nazwa: str
    data: date
    rodzaj: str  # "przegląd" | "odczyt licznika" | "płatność" | "koniec umowy"


@dataclass
class Wyposazenie:
    nazwa: str
    pokoj: str
    gwarancja_do: date | None = None


@dataclass
class OgloszenieNajmu:
    mieszkanie_id: int
    portal: str
    opublikowano: date
    ogladania: list[tuple[date, str]] = field(default_factory=list)  # (data, kandydat skrócony)


@dataclass
class EtapBudowy:
    nazwa: str
    status: str  # "planowany" | "w_trakcie" | "zrobione"
    wykonawca: str
    koszt_plan: Decimal
    koszt_fakt: Decimal | None = None
    odbior: date | None = None


@dataclass
class PlanDomu:
    budzet: Decimal
    projekt: str
    pozwolenia: list[tuple[str, str]]  # (dokument, status)
    harmonogram: list[tuple[str, date]]  # (etap, termin)


def _dzis() -> date:
    return timezone.localdate()


# ------------------------------------------------------------------ obecne mieszkanie

# TODO(backend): mieszkanie, w którym mieszkam (MIESZKANIE z obecne=True).
def get_current_flat() -> Mieszkanie:
    return Mieszkanie(1, "Obecne mieszkanie", "ul. Przykładowa 1/2, Warszawa", D("54.2"), "dobry", obecne=True)


# TODO(backend): koszty stałe obecnego mieszkania (czynsz, media, internet) — trafiają do FINANSE.
def get_fixed_costs() -> list[KosztStaly]:
    return [
        KosztStaly("Czynsz do wspólnoty", D("780.00"), 10),
        KosztStaly("Prąd (prognoza)", D("160.00"), 20),
        KosztStaly("Gaz", D("95.00"), 20),
        KosztStaly("Internet światłowód", D("69.99"), 5),
        KosztStaly("Ubezpieczenie (miesięcznie)", D("42.50"), 1),
    ]


# TODO(backend): dokumenty mieszkania (DOKUMENT: umowa, ubezpieczenie, protokoły) z datą ważności.
def get_documents() -> list[DokumentNieruchomosci]:
    d = _dzis()
    return [
        DokumentNieruchomosci("Akt notarialny", "umowa", None),
        DokumentNieruchomosci("Polisa mieszkaniowa", "ubezpieczenie", d + timedelta(days=45)),
        DokumentNieruchomosci("Protokół przeglądu gazowego", "protokół", d + timedelta(days=200)),
    ]


# TODO(backend): terminy (przeglądy, odczyty liczników, płatności) — źródło dla RZECZY OKRESOWE.
def get_deadlines() -> list[TerminNieruchomosci]:
    d = _dzis()
    return [
        TerminNieruchomosci("Odczyt wodomierzy", d + timedelta(days=6), "odczyt licznika"),
        TerminNieruchomosci("Czynsz do wspólnoty", d + timedelta(days=23), "płatność"),
        TerminNieruchomosci("Koniec polisy mieszkaniowej", d + timedelta(days=45), "koniec umowy"),
        TerminNieruchomosci("Przegląd kominiarski", d + timedelta(days=120), "przegląd"),
    ]


# TODO(backend): wyposażenie mieszkania (przedmioty z MAGAZYNU w lokalizacji „Mieszkanie”).
def get_equipment() -> list[Wyposazenie]:
    d = _dzis()
    return [
        Wyposazenie("Pralka", "łazienka", d + timedelta(days=300)),
        Wyposazenie("Lodówka", "kuchnia", d + timedelta(days=30)),
        Wyposazenie("Kanapa", "salon"),
    ]


# TODO(backend): usterki (opcjonalnie dla jednego mieszkania), najnowsze pierwsze.
def get_faults(mieszkanie_id: int | None = None) -> list[Usterka]:
    d = _dzis()
    wszystkie = [
        Usterka(1, 1, "Cieknie syfon pod zlewem", d - timedelta(days=2), "zgloszone", zdjecie="syfon.jpg"),
        Usterka(2, 1, "Nie domyka się okno w sypialni", d - timedelta(days=20), "w_naprawie", kto_naprawia="Serwis okien OknoFix", koszt=D("250.00")),
        Usterka(3, 1, "Wymiana żarówki w łazience", d - timedelta(days=40), "zrobione", kto_naprawia="sam", koszt=D("18.00")),
        Usterka(4, 2, "Uszkodzona bateria prysznicowa", d - timedelta(days=5), "zgloszone", od_najemcy=True),
        Usterka(5, 3, "Grzejnik nie grzeje", d - timedelta(days=9), "w_naprawie", od_najemcy=True, kto_naprawia="Hydraulik", koszt=D("300.00")),
    ]
    return sorted([u for u in wszystkie if mieszkanie_id is None or u.mieszkanie_id == mieszkanie_id],
                  key=lambda u: u.zgloszono, reverse=True)


# TODO(backend): jedna usterka po id.
def get_fault(id: int) -> Usterka | None:
    return next((u for u in get_faults() if u.id == id), None)


# ------------------------------------------------------------------ wynajem

# TODO(backend): moje mieszkania na wynajem (MIESZKANIE z obecne=False).
def get_my_flats() -> list[Mieszkanie]:
    return [
        Mieszkanie(2, "M2 Mokotów", "ul. Wynajmowa 3/14, Warszawa", D("38.5"), "po remoncie", wynajete=True),
        Mieszkanie(3, "M3 Praga", "ul. Inwestycyjna 8/2, Warszawa", D("47.0"), "dobry", wynajete=True),
        Mieszkanie(4, "Kawalerka Wola", "ul. Nowa 12/40, Warszawa", D("27.0"), "do remontu"),
    ]


# TODO(backend): mieszkanie po id (obecne lub na wynajem).
def get_flat(id: int) -> Mieszkanie | None:
    return next((m for m in [get_current_flat(), *get_my_flats()] if m.id == id), None)


# TODO(backend): aktywny najem mieszkania (None, gdy niewynajęte).
def get_rental(mieszkanie_id: int) -> Najem | None:
    d = _dzis()
    najmy = {
        2: Najem(1, 2, 2, D("2900.00"), 10, D("5800.00"), d - timedelta(days=200), d + timedelta(days=165), "protokol_M2.pdf"),
        3: Najem(2, 3, 2, D("3400.00"), 5, D("6800.00"), d - timedelta(days=330), d + timedelta(days=35), "protokol_M3.pdf"),
    }
    return najmy.get(mieszkanie_id)


# TODO(backend): najemca (KONTAKT) — tylko potrzebne pola.
def get_tenant(najem: Najem):
    return next((k for k in wspolne_mock.get_contacts("najemca") if k.id == najem.najemca_id), None)


# TODO(backend): wpłaty za najem, najnowsze pierwsze; status: "zaplacone" | "zalegle".
def get_payments(najem_id: int, status: str | None = None) -> list[Wplata]:
    d = _dzis().replace(day=1)
    wynik = []
    for i in range(6):
        m = (d - timedelta(days=31 * i)).replace(day=1)
        zalegla = (najem_id == 1 and i == 0) or (najem_id == 2 and i in (0, 1))
        kwota = D("2900.00") if najem_id == 1 else D("3400.00")
        wynik.append(Wplata(najem_id * 100 + i, najem_id, m, kwota, "zalegle" if zalegla else "zaplacone",
                            None if zalegla else m + timedelta(days=4)))
    return [w for w in wynik if status is None or w.status == status]


# TODO(backend): ogłoszenie i oglądania dla niewynajętego mieszkania.
def get_listing(mieszkanie_id: int) -> OgloszenieNajmu | None:
    if mieszkanie_id != 4:
        return None
    d = _dzis()
    return OgloszenieNajmu(4, "portal ogłoszeniowy", d - timedelta(days=6),
                           [(d + timedelta(days=1), "Kandydat A."), (d + timedelta(days=3), "Kandydat M.")])


# ------------------------------------------------------------------ zakup kolejnych

# TODO(backend): oferty z agenta „szukanie ofert” (portale, filtry), opcjonalnie po statusie.
def get_offers(status: str | None = None) -> list[Oferta]:
    d = _dzis()
    oferty = [
        Oferta(1, "2 pokoje, Ursus, blisko PKP", "ul. Dworcowa 5, Warszawa", D("520000"), D("41.0"), D("2700"), D("650"), "portal A", "nowa", d - timedelta(days=1)),
        Oferta(2, "Kawalerka Bemowo po remoncie", "ul. Górczewska 200, Warszawa", D("410000"), D("26.5"), D("2300"), D("480"), "portal B", "analiza", d - timedelta(days=4)),
        Oferta(3, "3 pokoje Białołęka", "ul. Modlińska 90, Warszawa", D("690000"), D("58.0"), D("3200"), D("900"), "portal A", "ogledziny", d - timedelta(days=10)),
        Oferta(4, "Kawalerka Śródmieście, parter", "ul. Marszałkowska 1, Warszawa", D("560000"), D("24.0"), D("2600"), D("600"), "portal B", "odrzucone", d - timedelta(days=20), "Za niska rentowność, parter od ulicy"),
    ]
    return [o for o in oferty if status is None or o.status == status]


# TODO(backend): oferta po id.
def get_offer(id: int) -> Oferta | None:
    return next((o for o in get_offers() if o.id == id), None)


PROG_RENTOWNOSCI_NETTO = D("5.0")


def _proc(a: Decimal, b: Decimal) -> Decimal:
    return (D(100) * a / b).quantize(D("0.01"), ROUND_HALF_UP) if b else D(0)


# TODO(backend): analiza opłacalności (cena, czynsz rynkowy, koszty, rentowność; podatek ryczałt 8,5%, pustostan 1 mies.).
def analyze_offer(cena: Decimal, metraz: Decimal, czynsz_rynkowy: Decimal, koszty_miesieczne: Decimal,
                  miesiace_najmu: int = 11, podatek_proc: Decimal = D("8.5")) -> AnalizaOferty:
    przychod = czynsz_rynkowy * miesiace_najmu
    podatek = przychod * podatek_proc / 100
    koszty = koszty_miesieczne * 12 + podatek
    zysk = przychod - koszty
    netto = _proc(zysk, cena)
    return AnalizaOferty(
        cena_za_m2=(cena / metraz).quantize(D("1"), ROUND_HALF_UP) if metraz else D(0),
        przychod_roczny=przychod.quantize(D("0.01")),
        koszty_roczne=koszty.quantize(D("0.01")),
        zysk_roczny=zysk.quantize(D("0.01")),
        rentownosc_brutto=_proc(czynsz_rynkowy * 12, cena),
        rentownosc_netto=netto,
        zwrot_lat=(cena / zysk).quantize(D("0.1"), ROUND_HALF_UP) if zysk > 0 else D(0),
        oplaca_sie=netto >= PROG_RENTOWNOSCI_NETTO,
        prog_netto=PROG_RENTOWNOSCI_NETTO,
    )


# ------------------------------------------------------------------ własny dom

# TODO(backend): działki z agenta „szukanie działki” (ogłoszenia, przetargi), opcjonalnie po statusie.
def get_plots(status: str | None = None) -> list[Dzialka]:
    dzialki = [
        Dzialka(1, "Józefów, ul. Leśna", 1200, D("420000"), "MPZP: zabudowa jednorodzinna", ["prąd", "woda", "gaz"], "asfalt, 25 min do centrum", "prostokąt 25×48 m", "piaski, suchy", "portal A", "analiza"),
        Dzialka(2, "Wiązowna", 1500, D("310000"), "brak MPZP – potrzebne WZ", ["prąd"], "droga gruntowa 300 m", "trapez, wąski front 14 m", "glina, wysoki poziom wód", "przetarg gminny", "nowa"),
        Dzialka(3, "Konstancin", 1000, D("650000"), "MPZP: zabudowa jednorodzinna", ["prąd", "woda", "kanalizacja", "gaz"], "asfalt", "kwadrat", "piaski", "portal B", "odrzucone", "Cena powyżej budżetu"),
    ]
    return [x for x in dzialki if status is None or x.status == status]


# TODO(backend): działka po id.
def get_plot(id: int) -> Dzialka | None:
    return next((x for x in get_plots() if x.id == id), None)


# TODO(backend): analiza działki (MPZP / WZ, media, dojazd, kształt, grunt) → lista ocen kryteriów.
def analyze_plot(d: Dzialka) -> tuple[list[OcenaKryterium], bool]:
    oceny = [
        OcenaKryterium("MPZP / WZ", d.mpzp, d.mpzp.startswith("MPZP")),
        OcenaKryterium("Media", ", ".join(d.media), {"prąd", "woda"} <= set(d.media)),
        OcenaKryterium("Dojazd", d.dojazd, "asfalt" in d.dojazd),
        OcenaKryterium("Kształt", d.ksztalt, "wąski" not in d.ksztalt),
        OcenaKryterium("Grunt", d.grunt, "glina" not in d.grunt and "wysoki" not in d.grunt),
        OcenaKryterium("Cena", f"{d.cena} zł ({(d.cena / d.powierzchnia_m2).quantize(D('1'))} zł/m²)", d.cena <= D("450000")),
    ]
    return oceny, all(o.ok for o in oceny)


# TODO(backend): plan domu (budżet, projekt, pozwolenia, harmonogram).
def get_house_plan() -> PlanDomu:
    d = _dzis()
    return PlanDomu(
        D("950000"), "Projekt gotowy „Dom pod lasem 2”, 128 m²",
        [("Wypis z MPZP", "zrobione"), ("Warunki przyłączy", "w_trakcie"), ("Pozwolenie na budowę", "planowany")],
        [("Zakup działki", d + timedelta(days=60)), ("Pozwolenie na budowę", d + timedelta(days=180)),
         ("Stan surowy", d + timedelta(days=400)), ("Odbiór i przeprowadzka", d + timedelta(days=700))],
    )


# TODO(backend): etapy budowy / zakupu (wykonawcy, koszty, odbiory).
def get_build_stages() -> list[EtapBudowy]:
    return [
        EtapBudowy("Fundamenty", "planowany", "Firma Budmax", D("85000")),
        EtapBudowy("Stan surowy otwarty", "planowany", "Firma Budmax", D("210000")),
        EtapBudowy("Dach", "planowany", "Dekarz Kowal", D("95000")),
        EtapBudowy("Instalacje", "planowany", "—", D("120000")),
    ]


# TODO(backend): protokół „wokół domu” po budowie (przeprowadzka, media, ubezpieczenie, zmiana adresu, przeglądy).
def get_moving_protocol() -> list[tuple[str, bool]]:
    return [
        ("Umowy na media (prąd, woda, gaz, internet)", False),
        ("Ubezpieczenie domu", False),
        ("Zmiana adresu: urząd, bank, pracodawca", False),
        ("Przeglądy: kominiarski, gazowy, elektryczny", False),
        ("Przeprowadzka: termin i firma", False),
        ("Lokalizacja bazowa w HomeBase", False),
    ]


# TODO(backend): wpłata po id.
def get_payment(id: int) -> Wplata | None:
    return next((w for n in (1, 2) for w in get_payments(n) if w.id == id), None)


# TODO(backend): podsumowanie modułu na stronę główną.
def get_summary() -> dict:
    zalegle = [w for n in (1, 2) for w in get_payments(n, "zalegle")]
    return {
        "usterki_otwarte": sum(1 for u in get_faults() if u.status != "zrobione"),
        "zalegle_wplaty": len(zalegle),
        "zalegle_kwota": sum((w.kwota for w in zalegle), D(0)),
        "nowe_oferty": len(get_offers("nowa")),
        "dzialki_do_analizy": len([x for x in get_plots() if x.status in ("nowa", "analiza")]),
        "najblizszy_termin": min(get_deadlines(), key=lambda t: t.data),
    }
