"""Dane przykładowe modułu jedzenie.

Encje z docs/ekrany_modulow.md („baza danych”): PRZEPIS, WERSJA_PRZEPISU, SKLADNIK_PRZEPISU,
PRODUKT (makro na 100 g; PRODUKT ↔ PRZEDMIOT w MAGAZYNIE).
Przeliczenia makro to też funkcje do zastąpienia przez backend (BACKEND_TODO.md).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.utils import timezone

D = Decimal
MAKRA = ("kcal", "bialko", "tluszcz", "wegle")
NAZWY_MAKR = {"kcal": "kcal", "bialko": "białko", "tluszcz": "tłuszcz", "wegle": "węglowodany"}
TOLERANCJA_PROC = 3.0  # „trafione dokładnie”, gdy każde makro różni się o ≤ 3 %


@dataclass
class Makro:
    kcal: Decimal = D(0)
    bialko: Decimal = D(0)
    tluszcz: Decimal = D(0)
    wegle: Decimal = D(0)

    def razy(self, k) -> "Makro":
        k = D(str(k))
        return Makro(*(_zaokr(getattr(self, m) * k) for m in MAKRA))

    def __add__(self, o: "Makro") -> "Makro":
        return Makro(*(getattr(self, m) + getattr(o, m) for m in MAKRA))


@dataclass
class Produkt:
    """PRODUKT: wartości na 100 g."""

    id: int
    nazwa: str
    na_100g: Makro
    przedmiot_id: int | None = None  # PRZEDMIOT w MAGAZYNIE


@dataclass
class SkladnikPrzepisu:
    id: int
    produkt_id: int
    gramy: Decimal


@dataclass
class Przepis:
    id: int
    nazwa: str
    porcje: int
    skladniki: list[SkladnikPrzepisu]
    kroki: list[str]
    zrodlo_makro: str = "skladniki"  # "skladniki" | "reczne"
    makro_reczne_calosc: Makro | None = None
    tagi: list[str] = field(default_factory=list)
    # Widoczny dla gości z przyznanym modułem Jedzenie (bez makro, planu, spiżarni, zakupów).
    udostepniony: bool = False


@dataclass
class WersjaPrzepisu:
    id: int
    przepis_id: int
    nazwa: str
    utworzono: date
    makro_porcja: Makro
    skrot_sha256: str  # synchronizacja z agentem przepisów


@dataclass
class PozycjaSkladnika:
    """Składnik z policzonym makro (do karty przepisu i podglądu)."""

    skladnik: SkladnikPrzepisu
    produkt: Produkt
    gramy: Decimal
    makro: Makro
    gramy_przed: Decimal | None = None

    @property
    def zmieniony(self) -> bool:
        return self.gramy_przed is not None and self.gramy_przed != self.gramy


@dataclass
class RoznicaMakra:
    makro: str
    cel: Decimal
    wynik: Decimal
    roznica: Decimal
    roznica_proc: Decimal

    @property
    def nazwa(self) -> str:
        return NAZWY_MAKR[self.makro]


@dataclass
class Przeliczenie:
    tryb: str  # "calosc" | "wybrane"
    pozycje: list[PozycjaSkladnika]
    makro_porcja: Makro
    makro_calosc: Makro
    cel_porcja: Makro
    dokladnie: bool
    roznice: list[RoznicaMakra]
    wspolczynnik: Decimal | None = None  # przy skalowaniu całej porcji
    uwaga: str = ""


@dataclass
class PosilekPlanu:
    dzien: date
    pora: str  # "śniadanie" | "obiad" | "kolacja" | "przekąska"
    przepis_id: int | None
    nazwa: str
    porcje: int = 1


@dataclass
class PartiaSpizarni:
    """Partia z MAGAZYNU w lokalizacji spiżarnia / lodówka."""

    id: int
    nazwa: str
    ilosc: str
    lokalizacja: str
    termin: date | None
    przedmiot_id: int | None = None

    @property
    def dni_do_terminu(self) -> int | None:
        return None if self.termin is None else (self.termin - timezone.localdate()).days


@dataclass
class PozycjaZakupow:
    """Lista zakupów wspólna z MAGAZYNEM (ta sama encja co magazyn.mock.PozycjaListy)."""

    id: int
    nazwa: str
    ilosc: str
    zrodlo: str  # "plan posiłków" | "spiżarnia" | "magazyn" | "ręcznie"
    przedmiot_id: int | None = None
    odhaczona: bool = False


def _zaokr(x, miejsca="0.1") -> Decimal:
    return D(str(x)).quantize(D(miejsca), ROUND_HALF_UP)


# ------------------------------------------------------------------ produkty i przepisy

# TODO(backend): tabela wartości składników (PRODUKT, makro na 100 g), opcjonalnie filtr po nazwie.
def get_products(q: str = "") -> list[Produkt]:
    p = [
        Produkt(1, "Pierś z kurczaka", Makro(D("110"), D("23.0"), D("1.5"), D("0.0")), 21),
        Produkt(2, "Ryż biały (suchy)", Makro(D("350"), D("7.0"), D("0.6"), D("78.0")), 22),
        Produkt(3, "Brokuł", Makro(D("34"), D("2.8"), D("0.4"), D("6.6"))),
        Produkt(4, "Oliwa z oliwek", Makro(D("884"), D("0.0"), D("100.0"), D("0.0")), 23),
        Produkt(5, "Płatki owsiane", Makro(D("372"), D("13.0"), D("7.0"), D("60.0")), 24),
        Produkt(6, "Mleko 2%", Makro(D("50"), D("3.4"), D("2.0"), D("4.8")), 2),
        Produkt(7, "Banan", Makro(D("89"), D("1.1"), D("0.3"), D("23.0"))),
        Produkt(8, "Masło orzechowe", Makro(D("600"), D("25.0"), D("50.0"), D("14.0"))),
        Produkt(9, "Makaron pełnoziarnisty (suchy)", Makro(D("348"), D("13.0"), D("2.5"), D("64.0"))),
        Produkt(10, "Pomidory krojone (puszka)", Makro(D("22"), D("1.1"), D("0.2"), D("3.6"))),
        Produkt(11, "Ser parmezan", Makro(D("392"), D("35.0"), D("26.0"), D("3.2"))),
    ]
    q = q.strip().lower()
    return [x for x in p if q in x.nazwa.lower()] if q else p


# TODO(backend): produkt po id.
def get_product(id: int) -> Produkt | None:
    return next((p for p in get_products() if p.id == id), None)


# TODO(backend): przepisy (PRZEPIS + SKLADNIK_PRZEPISU), opcjonalnie wyszukiwanie po nazwie / tagu.
def get_recipes(q: str = "") -> list[Przepis]:
    przepisy = [
        Przepis(1, "Kurczak z ryżem i brokułem", 2,
                [SkladnikPrzepisu(1, 1, D("300")), SkladnikPrzepisu(2, 2, D("150")),
                 SkladnikPrzepisu(3, 3, D("300")), SkladnikPrzepisu(4, 4, D("15"))],
                ["Ugotuj ryż.", "Pokrój kurczaka i usmaż na oliwie.", "Ugotuj brokuł na parze.", "Połącz i dopraw."],
                tagi=["obiad", "wysokobiałkowe"], udostepniony=True),
        Przepis(2, "Owsianka z bananem i masłem orzechowym", 1,
                [SkladnikPrzepisu(5, 5, D("60")), SkladnikPrzepisu(6, 6, D("250")),
                 SkladnikPrzepisu(7, 7, D("120")), SkladnikPrzepisu(8, 8, D("15"))],
                ["Zagotuj mleko z płatkami.", "Dodaj pokrojonego banana.", "Na wierzch masło orzechowe."],
                tagi=["śniadanie"]),
        Przepis(3, "Makaron z pomidorami i parmezanem", 3,
                [SkladnikPrzepisu(9, 9, D("300")), SkladnikPrzepisu(10, 10, D("400")),
                 SkladnikPrzepisu(11, 11, D("45")), SkladnikPrzepisu(12, 4, D("20"))],
                ["Ugotuj makaron al dente.", "Podgrzej pomidory z oliwą.", "Wymieszaj, posyp parmezanem."],
                tagi=["obiad", "wege"], udostepniony=True),
        Przepis(4, "Zupa babci (makro z etykiety)", 4,
                [], ["Według zeszytu babci."], zrodlo_makro="reczne",
                makro_reczne_calosc=Makro(D("1200"), D("60.0"), D("40.0"), D("150.0")), tagi=["zupa"]),
    ]
    q = q.strip().lower()
    if not q:
        return przepisy
    return [p for p in przepisy if q in p.nazwa.lower() or any(q in t for t in p.tagi)]


# TODO(backend): przepis po id.
def get_recipe(id: int) -> Przepis | None:
    return next((p for p in get_recipes() if p.id == id), None)


# TODO(backend): wersje przepisu (WERSJA_PRZEPISU); oryginał nigdy nie jest nadpisywany.
def get_recipe_versions(przepis_id: int) -> list[WersjaPrzepisu]:
    if przepis_id != 1:
        return []
    d = timezone.localdate()
    return [WersjaPrzepisu(1, 1, "Więcej białka (+kurczak)", d - timedelta(days=12),
                           Makro(D("640"), D("62.0"), D("13.0"), D("68.0")), "9f2c…e41a")]


# ------------------------------------------------------------------ makro

# TODO(backend): makro jednej pozycji (gramy × makro na 100 g).
def macro_for(produkt: Produkt, gramy) -> Makro:
    return produkt.na_100g.razy(D(str(gramy)) / 100)


def _pozycje(przepis: Przepis, gramy: dict[int, Decimal] | None = None) -> list[PozycjaSkladnika]:
    wynik = []
    produkty = {p.id: p for p in get_products()}
    for s in przepis.skladniki:
        g = gramy.get(s.id, s.gramy) if gramy else s.gramy
        prod = produkty[s.produkt_id]
        wynik.append(PozycjaSkladnika(s, prod, g, macro_for(prod, g), s.gramy if gramy is not None else None))
    return wynik


# TODO(backend): makro przepisu na całość i na porcję (ze składników albo wpisane ręcznie).
def compute_macro(przepis: Przepis) -> tuple[list[PozycjaSkladnika], Makro, Makro]:
    """Zwraca (pozycje ze składnikami, makro na całość, makro na porcję)."""
    if przepis.zrodlo_makro == "reczne" and przepis.makro_reczne_calosc:
        calosc = przepis.makro_reczne_calosc
        return [], calosc, calosc.razy(D(1) / przepis.porcje)
    pozycje = _pozycje(przepis)
    calosc = sum((p.makro for p in pozycje), Makro())
    return pozycje, calosc, calosc.razy(D(1) / przepis.porcje)


def _blad(wynik: dict[str, float], cel: dict[str, float]) -> float:
    """Suma kwadratów błędów względnych (tylko makra z celem > 0)."""
    return sum(((wynik[m] - cel[m]) / cel[m]) ** 2 for m in MAKRA if cel[m] > 0)


def _jako_float(m: Makro) -> dict[str, float]:
    return {k: float(getattr(m, k)) for k in MAKRA}


# TODO(backend): przeliczenie przepisu do docelowego makro na porcję.
def recalc(przepis: Przepis, cel_porcja: Makro, tryb: str = "calosc", wybrane_ids: list[int] | None = None) -> Przeliczenie:
    """tryb="calosc": wszystkie składniki × wspólny współczynnik (skalowanie porcji).
    tryb="wybrane": zmieniają się tylko gramatury wybranych składników (np. więcej kurczaka = więcej białka).
    Szuka najbliższego wyniku; `dokladnie`, gdy każde makro z celem różni się o ≤ TOLERANCJA_PROC %.
    """
    cel = _jako_float(cel_porcja)
    uwaga = ""
    wsp = None
    _, calosc0, porcja0 = compute_macro(przepis)

    if przepis.zrodlo_makro == "reczne" or not przepis.skladniki:
        tryb = "calosc"
        uwaga = "Makro wpisane ręcznie: można tylko skalować całą porcję." if przepis.zrodlo_makro == "reczne" else ""

    if tryb == "calosc":
        baza = _jako_float(porcja0)
        najlepszy = min((k / 100 for k in range(10, 401)),
                        key=lambda k: _blad({m: baza[m] * k for m in MAKRA}, cel))
        wsp = _zaokr(najlepszy, "0.01")
        gramy = {s.id: _zaokr(s.gramy * wsp, "1") for s in przepis.skladniki}
    else:
        ids = set(wybrane_ids or [])
        if not ids:
            uwaga = "Nie wybrano składników: gramatury bez zmian."
        produkty = {p.id: p for p in get_products()}
        gramy_f = {s.id: float(s.gramy) for s in przepis.skladniki}
        na_g = {s.id: _jako_float(produkty[s.produkt_id].na_100g) for s in przepis.skladniki}

        def porcja(g):
            return {m: sum(na_g[i][m] * g[i] / 100 for i in g) / przepis.porcje for m in MAKRA}

        # spadek po współrzędnych: kolejno każdy wybrany składnik, krok 5 g, kilka rund
        for _ in range(6):
            for s in przepis.skladniki:
                if s.id not in ids:
                    continue
                gora = max(float(s.gramy) * 4, 50.0)
                opcje = [x * 5.0 for x in range(int(gora // 5) + 1)]
                gramy_f[s.id] = min(opcje, key=lambda v: _blad(porcja({**gramy_f, s.id: v}), cel))
        gramy = {i: _zaokr(v, "1") for i, v in gramy_f.items()}

    if przepis.zrodlo_makro == "reczne":
        calosc = calosc0.razy(wsp)
        pozycje = []
    else:
        pozycje = _pozycje(przepis, gramy)
        calosc = sum((p.makro for p in pozycje), Makro())
    porcja = calosc.razy(D(1) / przepis.porcje)

    roznice = []
    for m in MAKRA:
        c, w = getattr(cel_porcja, m), getattr(porcja, m)
        proc = _zaokr((w - c) / c * 100, "0.1") if c else D(0)
        roznice.append(RoznicaMakra(m, c, w, _zaokr(w - c), proc))
    dokladnie = all(abs(r.roznica_proc) <= D(str(TOLERANCJA_PROC)) for r in roznice if r.cel > 0)
    return Przeliczenie(tryb, pozycje, porcja, calosc, cel_porcja, dokladnie, roznice, wsp, uwaga)


# ------------------------------------------------------------------ plan, spiżarnia, zakupy

# TODO(backend): plan posiłków na tydzień zaczynający się w poniedziałek `od`.
def get_meal_plan(od: date) -> list[PosilekPlanu]:
    plan = []
    for i in range(7):
        d = od + timedelta(days=i)
        plan.append(PosilekPlanu(d, "śniadanie", 2, "Owsianka z bananem i masłem orzechowym"))
        if i % 2 == 0:
            plan.append(PosilekPlanu(d, "obiad", 1, "Kurczak z ryżem i brokułem", 2))
        else:
            plan.append(PosilekPlanu(d, "obiad", 3, "Makaron z pomidorami i parmezanem", 2))
    plan.append(PosilekPlanu(od + timedelta(days=5), "kolacja", None, "Wyjście: pizza"))
    return plan


# TODO(backend): partie z MAGAZYNU w lokalizacjach „spiżarnia” i „lodówka”.
def get_pantry() -> list[PartiaSpizarni]:
    d = timezone.localdate()
    return [
        PartiaSpizarni(1, "Pierś z kurczaka", "600 g", "lodówka", d + timedelta(days=1), 21),
        PartiaSpizarni(2, "Mleko 2%", "1 l", "lodówka", d + timedelta(days=3), 2),
        PartiaSpizarni(3, "Brokuł", "1 szt.", "lodówka", d + timedelta(days=2)),
        PartiaSpizarni(4, "Ryż biały", "800 g", "spiżarnia", d + timedelta(days=300), 22),
        PartiaSpizarni(5, "Płatki owsiane", "400 g", "spiżarnia", d + timedelta(days=120), 24),
        PartiaSpizarni(6, "Jogurt naturalny", "2 szt.", "lodówka", d - timedelta(days=1)),
        PartiaSpizarni(7, "Oliwa z oliwek", "0,5 l", "spiżarnia", None, 23),
    ]


# TODO(backend): partie z terminem w ciągu `dni` dni (lub po terminie) → alert „zużyj najpierw”.
def get_expiring(dni: int = 3) -> list[PartiaSpizarni]:
    return sorted([p for p in get_pantry() if p.dni_do_terminu is not None and p.dni_do_terminu <= dni],
                  key=lambda p: p.termin)


# TODO(backend): lista zakupów wspólna z MAGAZYNEM (braki z planu posiłków + minimum z magazynu + ręczne).
def get_shopping_list() -> list[PozycjaZakupow]:
    return [
        PozycjaZakupow(1, "Mleko 2%", "2 l", "magazyn", 2, True),
        PozycjaZakupow(3, "Kawa ziarnista", "1 opak.", "magazyn", 10),
        PozycjaZakupow(4, "Pomidory", "0,5 kg", "ręcznie"),
        PozycjaZakupow(11, "Banany", "7 szt.", "plan posiłków"),
        PozycjaZakupow(12, "Makaron pełnoziarnisty", "500 g", "plan posiłków", None),
        PozycjaZakupow(13, "Parmezan", "100 g", "plan posiłków"),
    ]


# ---------------------------------------------------------------------------
# Widok gościa (moduł do przyznania): tylko przepisy z flagą „udostępniony”.
# Bez makro, planu posiłków, spiżarni i zakupów.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SkladnikGoscia:
    nazwa: str
    gramy: Decimal


@dataclass(frozen=True)
class PrzepisGoscia:
    id: int
    nazwa: str
    porcje: int
    tagi: tuple[str, ...]
    skladniki: tuple[SkladnikGoscia, ...] = ()
    kroki: tuple[str, ...] = ()


def _dla_goscia(p: Przepis, pelny: bool) -> PrzepisGoscia:
    if not pelny:
        return PrzepisGoscia(p.id, p.nazwa, p.porcje, tuple(p.tagi))
    skl = []
    for s in p.skladniki:
        prod = get_product(s.produkt_id)
        skl.append(SkladnikGoscia(prod.nazwa if prod else "?", s.gramy))
    return PrzepisGoscia(p.id, p.nazwa, p.porcje, tuple(p.tagi), tuple(skl), tuple(p.kroki))


# TODO(backend): przepisy z flagą „udostępniony” (lista dla gościa, bez składników i kroków).
def get_shared_recipes(q: str = "") -> list[PrzepisGoscia]:
    return [_dla_goscia(p, False) for p in get_recipes(q) if p.udostepniony]


# TODO(backend): jeden udostępniony przepis dla gościa (None, gdy brak lub nieudostępniony).
def get_shared_recipe(id: int) -> PrzepisGoscia | None:
    p = get_recipe(id)
    return _dla_goscia(p, True) if p and p.udostepniony else None
