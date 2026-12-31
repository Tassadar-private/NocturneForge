"""Widoki kalendarza. Dane wyłącznie z kalendarz.mock (patrz BACKEND_TODO.md)."""

from __future__ import annotations

import calendar as std_calendar
from datetime import date, datetime, timedelta
from urllib.parse import urlencode

from django.http import Http404
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone
from django_htmx.http import reswap, retarget

from wspolne.utils import albo_404, czy_htmx, dialog, fragment, renderuj, zapis_stub

from wspolne import dostep

from . import forms as f
from . import mock

PO_ZAPISIE = "kalendarz/partials/po_zapisie.html"
MIESIACE = ["styczeń", "luty", "marzec", "kwiecień", "maj", "czerwiec", "lipiec", "sierpień",
            "wrzesień", "październik", "listopad", "grudzień"]
MIESIACE_DOP = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia",
                "września", "października", "listopada", "grudnia"]
DNI_PELNE = ["poniedziałek", "wtorek", "środa", "czwartek", "piątek", "sobota", "niedziela"]
AKCJE = {"edytuj": "Edycja", "przesun": "Przesunięcie", "usun": "Usuwanie"}


# ------------------------------------------------------------------ pomocnicze

def _data(tekst: str | None, domyslna: date | None) -> date | None:
    try:
        return date.fromisoformat(tekst) if tekst else domyslna
    except ValueError:
        return domyslna


def _kontekst_wspolny() -> dict:
    return {
        "kategorie": {k.id: k for k in mock.get_categories()},
        "kalendarze": {k.id: k for k in mock.get_calendars()},
        "rodzaje": mock.RODZAJE,
    }


def _konflikty_w_dniu(wydarzenia) -> set[str]:
    """Id wydarzeń, które w danym dniu nachodzą na inne (oznaczenie w siatce)."""
    wynik = set()
    zwykle = [e for e in wydarzenia if not e.caly_dzien and e.status != "wstepne"]
    for i, a in enumerate(zwykle):
        for b in zwykle[i + 1:]:
            if a.start < b.koniec and b.start < a.koniec:
                wynik.update({a.id, b.id})
    return wynik


def _tydzien_ctx(request) -> dict:
    dzis = timezone.localdate()
    pn = mock.poczatek_tygodnia(_data(request.GET.get("od"), dzis))
    nd = pn + timedelta(days=6)
    # TODO(backend): kalendarz.mock.get_week_events(start, end)
    wydarzenia = mock.get_week_events(pn, nd)
    dni = []
    for i in range(7):
        d = pn + timedelta(days=i)
        tego_dnia = [e for e in wydarzenia if d in e.dni()]
        dni.append({
            "data": d,
            "nazwa": DNI_PELNE[i],
            "dzis": d == dzis,
            "calodniowe": [e for e in tego_dnia if e.caly_dzien or len(e.dni()) > 1],
            "wydarzenia": [e for e in tego_dnia if not (e.caly_dzien or len(e.dni()) > 1)],
            "konflikty": _konflikty_w_dniu(tego_dnia),
        })
    return {
        **_kontekst_wspolny(),
        "widok": "tydzien",
        "pn": pn, "nd": nd, "dni": dni,
        "poprzedni": pn - timedelta(days=7), "nastepny": pn + timedelta(days=7), "dzis": dzis,
        "nr_tygodnia": pn.isocalendar()[1],
        "tytul_okresu": _tytul_tygodnia(pn, nd),
    }


def _tytul_tygodnia(pn: date, nd: date) -> str:
    if pn.month == nd.month:
        return f"{pn.day}–{nd.day} {MIESIACE_DOP[nd.month - 1]} {nd.year}"
    rok_pn = f" {pn.year}" if pn.year != nd.year else ""
    return f"{pn.day} {MIESIACE_DOP[pn.month - 1]}{rok_pn} – {nd.day} {MIESIACE_DOP[nd.month - 1]} {nd.year}"


def _miesiac_ctx(request) -> dict:
    dzis = timezone.localdate()
    try:
        rok, mies = (int(x) for x in request.GET.get("m", "").split("-"))
        date(rok, mies, 1)
    except ValueError:
        rok, mies = dzis.year, dzis.month
    # TODO(backend): kalendarz.mock.get_month_events(rok, miesiac)
    wydarzenia = mock.get_month_events(rok, mies)
    tygodnie = []
    for tydzien in std_calendar.Calendar(firstweekday=0).monthdatescalendar(rok, mies):
        tygodnie.append([
            {"data": d, "w_miesiacu": d.month == mies, "dzis": d == dzis,
             "wydarzenia": [e for e in wydarzenia if d in e.dni()]}
            for d in tydzien
        ])
    pierwszy = date(rok, mies, 1)
    poprz = (pierwszy - timedelta(days=1)).replace(day=1)
    nast = (pierwszy + timedelta(days=32)).replace(day=1)
    return {
        **_kontekst_wspolny(),
        "widok": "miesiac",
        "tygodnie": tygodnie, "rok": rok, "miesiac": mies, "nazwa_miesiaca": MIESIACE[mies - 1],
        "poprzedni": f"{poprz:%Y-%m}", "nastepny": f"{nast:%Y-%m}", "dni_naglowki": mock.DNI_TYGODNIA,
        "tytul_okresu": f"{MIESIACE[mies - 1].capitalize()} {rok}",
    }


def _ids(request) -> list[str]:
    """Id wybranych wydarzeń z POST i z adresu (formularze akcji wysyłają POST na adres z ?ids=)."""
    wynik = []
    for i in request.POST.getlist("ids") + request.GET.getlist("ids"):
        if i and i not in wynik:
            wynik.append(i)
    return wynik[:50]


def _ukryte(dane, pomin=("csrfmiddlewaretoken", "decyzja_konfliktu")) -> list[tuple[str, str]]:
    """Pary (nazwa, wartość) do powtórzenia w ukrytych polach okna konfliktu."""
    return [(k, v) for k in dane.keys() if k not in pomin for v in dane.getlist(k)]


def _zapis_z_kontrola_konfliktu(request, form, start, koniec, *, pomin_ids, czas_zmieniony=True, regula=None,
                                ctx=None, form_cls=None, partial_formularza="wspolne/partials/formularz.html"):
    """Weryfikacja → Sprawdzenie konfliktów (pomijane, gdy czas bez zmian) → Konflikt? → zapis / okno konfliktu.

    decyzja_konfliktu z okna: "mimo_to" | "wstepne" | "przesun".
    regula: przy serii sprawdzane są wszystkie wystąpienia (do roku naprzód), nie tylko pierwsze.
    """
    ctx = dict(ctx or {})
    decyzja = request.POST.get("decyzja_konfliktu", "")
    if decyzja == "przesun" and form_cls is not None:
        # Rozwiązanie konfliktu: przesuń → formularz z proponowanym terminem → ponowne sprawdzenie.
        propozycja = mock.propose_slot(start, koniec, pomin_ids, regula)
        if propozycja:
            nowy = form_cls(form_cls.dane_z_propozycja(request.POST, propozycja))
            nowy.is_valid()
            ctx.update(form=nowy, komunikat_przesuniecia=propozycja)
            return fragment(request, "kalendarz/partials/formularz_wydarzenia.html", ctx, "Nowy termin")
        ctx["brak_propozycji"] = True
    if czas_zmieniony and decyzja not in ("mimo_to", "wstepne"):
        # TODO(backend): kalendarz.mock.check_conflicts(start, koniec, pomin_ids, regula)
        konflikty = mock.check_conflicts(start, koniec, pomin_ids, regula)
        if konflikty:
            ctx.update(
                konflikty=konflikty, start=start, koniec=koniec, regula_serii=regula, ukryte=_ukryte(request.POST),
                akcja_url=request.get_full_path(), mozna_przesunac=form_cls is not None,
                byly_pliki=bool(request.FILES), w_dialogu=czy_htmx(request),
                cel_formularza="#fa" if "formularz_akcji" in partial_formularza else "#fw",
            )
            odp = fragment(request, "kalendarz/partials/dialog_konflikt.html", ctx, "Konflikt terminów")
            if czy_htmx(request):
                # Okno konfliktu otwiera się w <dialog>; formularz zostaje na stronie.
                retarget(odp, "#nf-dialog-body")
                reswap(odp, "innerHTML")
            return odp
    if decyzja == "wstepne":
        ctx["uwaga_zapisu"] = "Zapis jako wstępne: wydarzenie nie blokuje terminu."
    elif decyzja == "mimo_to":
        ctx["uwaga_zapisu"] = "Zapis mimo konfliktu."
    elif not czas_zmieniony:
        ctx["uwaga_zapisu"] = "Czas bez zmian: sprawdzenie konfliktów pominięte."
    # TODO(backend): zapis do kalendarza z kontrolą etag i kolejką (patrz BACKEND_TODO.md: save_event).
    return zapis_stub(request, form, ctx=ctx, po_zapisie=PO_ZAPISIE, partial_formularza=partial_formularza)


# ------------------------------------------------------------------ widoki tydzień / miesiąc

def index(request):
    """KALENDARZ: widok tygodnia (domyślny). Gość dostaje osobny widok zajęty / wolny."""
    if not dostep.jest_wlascicielem(request):
        return renderuj(request, "kalendarz/gosc/tydzien.html", "kalendarz/gosc/partials/siatka_tydzien.html",
                        _gosc_tydzien_ctx(request))
    return renderuj(request, "kalendarz/tydzien.html", "kalendarz/partials/siatka_tydzien.html", _tydzien_ctx(request))


def miesiac(request):
    if not dostep.jest_wlascicielem(request):
        return renderuj(request, "kalendarz/gosc/miesiac.html", "kalendarz/gosc/partials/siatka_miesiac.html",
                        _gosc_miesiac_ctx(request))
    return renderuj(request, "kalendarz/miesiac.html", "kalendarz/partials/siatka_miesiac.html", _miesiac_ctx(request))


# ------------------------------------------------------------------ widok gościa
# Kontekst gościa budowany wyłącznie z kalendarz.mock.get_shared_busy() (ZajetyBlok):
# bez kategorii, kalendarzy, opisów, miejsc i plików.

def _gosc_tydzien_ctx(request, publiczny: bool = False) -> dict:
    dzis = timezone.localdate()
    pn = mock.poczatek_tygodnia(_data(request.GET.get("od"), dzis))
    nd = pn + timedelta(days=6)
    # TODO(backend): kalendarz.mock.get_shared_busy(start, end) / get_public_busy(start, end) dla niezalogowanych
    bloki = mock.get_public_busy(pn, nd) if publiczny else mock.get_shared_busy(pn, nd)
    dni = []
    for i in range(7):
        d = pn + timedelta(days=i)
        tego_dnia = sorted((b for b in bloki if d in b.dni()), key=lambda b: (not b.caly_dzien, b.start))
        dni.append({"data": d, "nazwa": DNI_PELNE[i], "dzis": d == dzis, "bloki": tego_dnia})
    return {
        "url_tygodnia": reverse("kalendarz:index"), "url_miesiaca": reverse("kalendarz:miesiac"),
        "widok": "tydzien", "pn": pn, "nd": nd, "dni": dni, "dzis": dzis,
        "poprzedni": pn - timedelta(days=7), "nastepny": pn + timedelta(days=7),
        "nr_tygodnia": pn.isocalendar()[1], "tytul_okresu": _tytul_tygodnia(pn, nd),
    }


def _gosc_miesiac_ctx(request) -> dict:
    dzis = timezone.localdate()
    try:
        rok, mies = (int(x) for x in request.GET.get("m", "").split("-"))
        date(rok, mies, 1)
    except ValueError:
        rok, mies = dzis.year, dzis.month
    pierwszy = date(rok, mies, 1)
    ostatni = (pierwszy.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    siatka = std_calendar.Calendar(firstweekday=0).monthdatescalendar(rok, mies)
    # TODO(backend): kalendarz.mock.get_shared_busy(start, end)
    bloki = mock.get_shared_busy(siatka[0][0], siatka[-1][-1])
    tygodnie = [[
        {"data": d, "w_miesiacu": d.month == mies, "dzis": d == dzis,
         "bloki": sorted((b for b in bloki if d in b.dni()), key=lambda b: (not b.caly_dzien, b.start))}
        for d in tydzien] for tydzien in siatka]
    poprz = (pierwszy - timedelta(days=1)).replace(day=1)
    nast = ostatni + timedelta(days=1)
    return {
        "url_tygodnia": reverse("kalendarz:index"), "url_miesiaca": reverse("kalendarz:miesiac"),
        "widok": "miesiac", "tygodnie": tygodnie, "rok": rok, "miesiac": mies,
        "nazwa_miesiaca": MIESIACE[mies - 1], "dni_naglowki": mock.DNI_TYGODNIA,
        "poprzedni": f"{poprz:%Y-%m}", "nastepny": f"{nast:%Y-%m}",
        "tytul_okresu": f"{MIESIACE[mies - 1].capitalize()} {rok}",
    }


def wydarzenie(request, id):
    # TODO(backend): kalendarz.mock.get_event(id)
    e = albo_404(mock.get_event(id))
    return dialog(request, "kalendarz/partials/wydarzenie.html", {**_kontekst_wspolny(), "e": e}, e.tytul)


def jak_dzialac(request):
    return render(request, "kalendarz/jak_dzialac.html")


# ------------------------------------------------------------------ dodawanie

def _pytania(request, typ, form=None) -> dict:
    """Lista rozwijana z rodzajem i pola wybranego rodzaju. Bez wyboru: sama lista."""
    ctx = {"typ": typ, "typy": f.TYPY, "dzien": _data(request.GET.get("dzien"), None)}
    if typ in f.KROKI:
        form_cls = f.KROKI[typ]
        # Zmiana rodzaju nie gubi wpisanej nazwy ani dnia.
        dzien = request.GET.get("dzien") or request.GET.get("data") or request.GET.get("data_od")
        init = {"data": dzien, "data_od": dzien} if _data(dzien, None) else {}
        init.update({k: v for k, v in request.GET.items() if v and k in form_cls.base_fields})
        ctx["form"] = form or form_cls(initial=init)
    return ctx


def dodaj(request):
    """Krok 1: lista rozwijana, a pod nią pola wybranego rodzaju (HTMX podmienia tylko pola)."""
    return renderuj(request, "kalendarz/dodaj_wybor.html", "kalendarz/partials/pytania_dodaj.html",
                    _pytania(request, request.GET.get("typ", "")))


def krok(request, typ):
    """Pytania dla typu; z ?sprawdz=1 krok 2: wynik i zapis.
    Odpowiedzi są w adresie, więc „Wstecz” w przeglądarce niczego nie gubi."""
    form_cls = f.KROKI.get(typ)
    if form_cls is None:
        raise Http404("Nieznany typ wydarzenia.")
    if not request.GET.get("sprawdz"):
        return render(request, "kalendarz/dodaj_wybor.html", _pytania(request, typ))
    ctx = {"typ": typ}
    form = form_cls(request.GET)
    ctx["form"] = form
    if not form.is_valid():
        return render(request, "kalendarz/dodaj_wybor.html", _pytania(request, typ, form))
    zmien = request.GET.copy()
    zmien.pop("sprawdz")
    ctx.update(tytul=form.cleaned_data["tytul"], zmien_url=f"{request.path}?{zmien.urlencode()}")
    ctx.update(_wynik_jednodniowe(form) if typ == "jednodniowe" else _wynik_dluzsze(form))
    return render(request, "kalendarz/krok_wynik.html", ctx)


def _opcja(form, termin, kolizje, powtarzaj=None) -> dict:
    """Termin do zapisania jednym przyciskiem: adres i ukryte pola pełnego formularza."""
    rodzaj, pola = f.dane_do_zapisu(form.cleaned_data["tytul"], termin, powtarzaj)
    if kolizje:  # użytkownik widzi listę kolizji nad przyciskiem, więc drugie okno konfliktu jest zbędne
        pola.append(("decyzja_konfliktu", "mimo_to"))
    szczegoly = {"start": f"{timezone.localtime(termin.start):%Y-%m-%dT%H:%M}",
                 "koniec": f"{timezone.localtime(termin.koniec):%Y-%m-%dT%H:%M}", "tytul": form.cleaned_data["tytul"]}
    if powtarzaj:
        szczegoly["czestotliwosc"] = powtarzaj
    url = reverse("kalendarz:dodaj_rodzaj", args=[rodzaj])
    return {"termin": termin, "ostatni_dzien": timezone.localtime(termin.koniec) - timedelta(seconds=1),
            "kolizje": kolizje, "url": url, "pola": pola, "szczegoly_url": f"{url}?{urlencode(szczegoly)}"}


def _wynik_jednodniowe(form) -> dict:
    start, koniec = form.termin()
    regula, powtarzaj = form.regula(), form.cleaned_data["powtarzaj"]
    if regula:
        # „Dni robocze” od soboty zaczynają się w poniedziałek.
        o = regula.wystapienia(start.date(), 1)[0] - start.date()
        start, koniec = start + o, koniec + o
    # TODO(backend): kalendarz.mock.check_conflicts(start, koniec, [], regula), propose_slot(start, koniec, None, regula)
    kolizje = mock.check_conflicts(start, koniec, regula=regula)
    propozycja = mock.propose_slot(start, koniec, regula=regula) if kolizje else None
    return {
        "regula": regula, "kolizje": kolizje,
        "moj": _opcja(form, mock.WolnyTermin(start, koniec), kolizje, powtarzaj),
        "propozycja": _opcja(form, propozycja, [], powtarzaj) if propozycja else None,
    }


def _wynik_dluzsze(form) -> dict:
    start, koniec = form.termin()
    kolizje = mock.check_conflicts(start, koniec)
    propozycja = None
    if kolizje:
        # TODO(backend): kalendarz.mock.find_free_ranges(od, ile_dni)
        termin, mniej = mock.find_free_ranges(start.date(), (koniec.date() - start.date()).days, 1, mock.SZUKAJ_DNI)[0]
        if len(mniej) < len(kolizje):
            propozycja = _opcja(form, termin, mniej)
    return {"kolizje": kolizje, "moj": _opcja(form, mock.WolnyTermin(start, koniec), kolizje), "propozycja": propozycja}


def dodaj_rodzaj(request, rodzaj):
    form_cls = f.FORMULARZE.get(rodzaj)
    if form_cls is None:
        raise Http404("Nieznany rodzaj wydarzenia.")
    ctx = {"rodzaj": rodzaj, "nazwa_rodzaju": mock.RODZAJE[rodzaj], "form_cls_nazwa": form_cls.__name__}
    if request.method == "POST":
        form = form_cls(request.POST, request.FILES)
        if form.is_valid():
            start, koniec = form.termin()
            ctx["regula"] = form.regula() if hasattr(form, "regula") else None
            return _zapis_z_kontrola_konfliktu(request, form, start, koniec, pomin_ids=[], ctx=ctx, regula=ctx["regula"],
                                               form_cls=form_cls,
                                               partial_formularza="kalendarz/partials/formularz_wydarzenia.html")
        ctx["form"] = form
        return fragment(request, "kalendarz/partials/formularz_wydarzenia.html", ctx, ctx["nazwa_rodzaju"])
    form = form_cls(initial=_initial_z_adresu(request, form_cls))
    ctx["form"] = form
    return render(request, "kalendarz/dodaj_form.html", ctx)


def _initial_z_adresu(request, form_cls) -> dict:
    """Wstępne wypełnienie z ?start=&koniec=&tytul= (z wolnych terminów, szybkiego dodania, kliknięcia w dzień)."""
    init = {}
    try:
        start = datetime.fromisoformat(request.GET["start"]) if request.GET.get("start") else None
        koniec = datetime.fromisoformat(request.GET["koniec"]) if request.GET.get("koniec") else None
    except ValueError:
        start = koniec = None
    if request.GET.get("dzien"):
        d = _data(request.GET["dzien"], timezone.localdate())
        start = datetime.combine(d, datetime.min.time()).replace(hour=18)
        koniec = start + timedelta(hours=1)
    if start and koniec:
        dane = form_cls.dane_z_terminem({}, timezone.make_aware(start) if timezone.is_naive(start) else start,
                                         timezone.make_aware(koniec) if timezone.is_naive(koniec) else koniec)
        init.update(dane)
        if form_cls is f.OkresoweForm:
            init["dni_tygodnia"] = [str(start.weekday())]
    for klucz in ("tytul", "miejsce", "kategoria", "czestotliwosc", "interwal"):
        if request.GET.get(klucz):
            init[klucz] = request.GET[klucz]
    return init


def regula_podglad(request):
    """Fragment: opis reguły powtarzania i najbliższe wystąpienia (podgląd na żywo)."""
    form = f.OkresoweForm(request.GET)
    form.is_valid()
    d = form.cleaned_data
    regula = None
    wystapienia = []
    if d.get("czestotliwosc") and d.get("interwal") and d.get("data"):
        regula = f.regula_z_danych(d)
        wystapienia = regula.wystapienia(d["data"], 5)
    ctx = {"regula": regula, "wystapienia": wystapienia,
           "pomijane": d["data"].day if regula and regula.czestotliwosc in ("co_miesiac", "co_rok") and d["data"].day > 28 else None}
    return fragment(request, "kalendarz/partials/regula_podglad.html", ctx,
                    "Podgląd reguły")


def szybkie(request):
    """Szybkie dodanie z tekstu lub szablonu → wspólny formularz wypełniony rozpoznanymi danymi."""
    if request.method == "POST":
        form = f.SzybkieForm(request.POST)
        if not form.is_valid():
            return fragment(request, "kalendarz/partials/szybkie_form.html", {"form": form}, "Szybkie dodanie")
        # TODO(backend): kalendarz.mock.parse_quick_text(tekst, szablon_id)
        wynik = mock.parse_quick_text(form.cleaned_data["tekst"] or "", form.cleaned_data["szablon"])
        form_cls = f.FORMULARZE[wynik.rodzaj]
        szablon = mock.get_template(form.cleaned_data["szablon"]) if form.cleaned_data["szablon"] else None
        init = form_cls.dane_z_terminem({}, wynik.start, wynik.koniec)
        init.update(tytul=wynik.tytul, miejsce=wynik.miejsce)
        if szablon:
            init["kategoria"] = szablon.kategoria_id
        ctx = {
            "wynik": wynik, "rodzaj": wynik.rodzaj, "nazwa_rodzaju": mock.RODZAJE[wynik.rodzaj],
            "form": form_cls(initial=init),
        }
        return fragment(request, "kalendarz/partials/szybkie_wynik.html", ctx, "Rozpoznane wydarzenie")
    return render(request, "kalendarz/szybkie.html", {"form": f.SzybkieForm(), "szablony": mock.get_templates()})


# ------------------------------------------------------------------ wybór i akcje (edycja / przesunięcie / usuwanie)

def wybierz(request):
    """Wybrane wydarzenia: lista z widoku tygodnia (lub wyników wyszukiwania) z polami wyboru."""
    akcja = request.GET.get("akcja", "edytuj")
    if akcja not in AKCJE:
        akcja = "edytuj"
    ctx = _tydzien_ctx(request)
    ctx.update(akcja=akcja, nazwa_akcji=AKCJE[akcja], akcje=AKCJE,
               wydarzenia=[e for d in ctx["dni"] for e in d["calodniowe"] + d["wydarzenia"]])
    # Wydarzenie kilkudniowe występuje w kilku dniach – pokazujemy raz.
    widziane, unikalne = set(), []
    for e in ctx["wydarzenia"]:
        if e.id not in widziane:
            widziane.add(e.id)
            unikalne.append(e)
    ctx["wydarzenia"] = unikalne
    return renderuj(request, "kalendarz/wybierz.html", "kalendarz/partials/wybierz_lista.html", ctx)


def akcja(request, akcja):
    """Wybrane wydarzenia → Cykliczne? → Zakres zmiany → Wybrana akcja → formularz akcji / zapis."""
    if akcja not in AKCJE:
        raise Http404("Nieznana akcja.")
    ids = _ids(request)
    # TODO(backend): kalendarz.mock.get_events(ids)
    wydarzenia = mock.get_events(ids)
    ctx = {**_kontekst_wspolny(), "akcja": akcja, "nazwa_akcji": AKCJE[akcja], "wydarzenia": wydarzenia, "ids": ids}
    if not wydarzenia:
        return fragment(request, "kalendarz/partials/brak_wyboru.html", ctx, AKCJE[akcja])

    cykliczne = any(e.cykliczne for e in wydarzenia)
    zakres = request.POST.get("zakres") or request.GET.get("zakres", "")
    if cykliczne and zakres not in ("to", "nastepne", "wszystkie"):
        # Cykliczne? tak → Zakres zmiany: to / to i następne / wszystkie
        return dialog(request, "kalendarz/partials/dialog_zakres.html", {**ctx, "form": f.ZakresForm()}, "Zakres zmiany")
    ctx["zakres"] = zakres
    ctx["nazwa_zakresu"] = dict(f.ZakresForm.base_fields["zakres"].choices).get(zakres, "")

    if akcja == "edytuj":
        return _akcja_edytuj(request, ctx, wydarzenia)
    if akcja == "przesun":
        return _akcja_przesun(request, ctx, wydarzenia)
    return _akcja_usun(request, ctx, wydarzenia)


def _akcja_edytuj(request, ctx, wydarzenia):
    if len(wydarzenia) == 1:
        e = wydarzenia[0]
        form_cls = f.FORMULARZE[e.rodzaj]
        ctx.update(rodzaj=e.rodzaj, nazwa_rodzaju=mock.RODZAJE[e.rodzaj], e=e)
        if request.method == "POST":
            form = form_cls(request.POST, request.FILES)
            ctx["form"] = form
            if form.is_valid():
                start, koniec = form.termin()
                czas_zmieniony = (start, koniec) != (e.start, e.koniec)
                regula, pomin = None, [e.id]
                if e.cykliczne and ctx["zakres"] in ("nastepne", "wszystkie"):
                    # Zmiana serii: sprawdzamy kolejne wystąpienia i pomijamy wszystkie z tej samej serii.
                    regula, pomin = form.regula(), [e.id, e.seria_id]
                    czas_zmieniony = czas_zmieniony or regula != e.regula
                return _zapis_z_kontrola_konfliktu(
                    request, form, start, koniec, pomin_ids=pomin, czas_zmieniony=czas_zmieniony, regula=regula, ctx=ctx,
                    form_cls=form_cls, partial_formularza="kalendarz/partials/formularz_wydarzenia.html")
            return fragment(request, "kalendarz/partials/formularz_wydarzenia.html", ctx, "Edycja")
        ctx["form"] = form_cls(initial=f.initial_z_wydarzenia(e))
        return renderuj(request, "kalendarz/akcja.html", "kalendarz/partials/formularz_wydarzenia.html", ctx)
    # Edycja detali przy kilku: tylko wspólne pola (czas bez zmian → bez sprawdzania konfliktów).
    form = f.EdycjaWieluForm(request.POST if request.method == "POST" else None)
    ctx["form"] = form
    if request.method == "POST":
        if form.is_valid():
            return _zapis_z_kontrola_konfliktu(request, form, None, None, pomin_ids=ids_z(ctx), czas_zmieniony=False,
                                               ctx=ctx, partial_formularza="kalendarz/partials/formularz_akcji.html")
        return fragment(request, "kalendarz/partials/formularz_akcji.html", ctx, "Edycja wielu")
    return renderuj(request, "kalendarz/akcja.html", "kalendarz/partials/formularz_akcji.html", ctx)


def ids_z(ctx) -> list[str]:
    return [e.id for e in ctx["wydarzenia"]]


def _akcja_przesun(request, ctx, wydarzenia):
    form = f.PrzesunForm(request.POST if request.method == "POST" else None)
    ctx["form"] = form
    if request.method == "POST":
        if form.is_valid():
            if form.cleaned_data["tryb"] == "data" and len(wydarzenia) > 1:
                form.add_error("nowy_start", "Nowy termin można podać tylko dla jednego wydarzenia. Użyj „o X godzin”.")
                return fragment(request, "kalendarz/partials/formularz_akcji.html", ctx, "Przesunięcie")
            terminy = [form.nowy_termin(e) for e in wydarzenia]
            ctx["nowe_terminy"] = list(zip(wydarzenia, terminy))
            start = min(t[0] for t in terminy)
            koniec = max(t[1] for t in terminy)
            return _zapis_z_kontrola_konfliktu(request, form, start, koniec, pomin_ids=ids_z(ctx), ctx=ctx,
                                               partial_formularza="kalendarz/partials/formularz_akcji.html")
        return fragment(request, "kalendarz/partials/formularz_akcji.html", ctx, "Przesunięcie")
    return renderuj(request, "kalendarz/akcja.html", "kalendarz/partials/formularz_akcji.html", ctx)


def _akcja_usun(request, ctx, wydarzenia):
    form = f.UsunForm(request.POST if request.method == "POST" else None)
    ctx["form"] = form
    if request.method == "POST":
        # Usuwanie: potwierdzenie → zapis do kalendarza (etag, kolejka) → po zapisie: cofnij
        ctx["w_dialogu"] = czy_htmx(request)
        return zapis_stub(request, form, ctx=ctx, po_zapisie=PO_ZAPISIE,
                          partial_formularza="kalendarz/partials/dialog_usun.html")
    return dialog(request, "kalendarz/partials/dialog_usun.html", ctx, "Usuwanie wydarzeń")


# ------------------------------------------------------------------ szukanie i wolne terminy

def szukaj(request):
    form = f.SzukajForm(request.GET or None)
    wyniki = []
    szukano = bool(request.GET)
    if form.is_valid():
        d = form.cleaned_data
        # TODO(backend): kalendarz.mock.search_events(tekst, od, do, kategoria_id)
        wyniki = mock.search_events(d.get("tekst", ""), d.get("od"), d.get("do"), d.get("kategoria"))
    ctx = {**_kontekst_wspolny(), "form": form, "wyniki": wyniki, "szukano": szukano, "akcje": AKCJE}
    return renderuj(request, "kalendarz/szukaj.html", "kalendarz/partials/wyniki.html", ctx)


def wolne(request):
    """Wolne terminy: lista rozwijana ?typ=jednodniowe|dluzsze, pod nią pola, a po „Sprawdź” (?szukaj=1) wynik."""
    typ = request.GET.get("typ") or ("jednodniowe" if request.GET.get("od") else "")
    ctx = {"typ": typ, "typy": f.TYPY}
    szukano = "szukaj" in request.GET or "od" in request.GET
    if typ in f.TYPY:
        form_cls = f.WolneForm if typ == "jednodniowe" else f.WolneDluzszeForm
        form = form_cls(request.GET if szukano else None, initial={"od": timezone.localdate()})
        ctx.update(form=form, szukano=szukano, krok_url=reverse("kalendarz:krok", args=[typ]))
        if szukano and form.is_valid():
            ctx.update(_wolne_dluzsze(form) if typ == "dluzsze" else _wolne_jednodniowe(form, form.cleaned_data))
    partial = "sloty" if szukano and "form" in ctx else "pytania_wolne"
    return renderuj(request, "kalendarz/wolne.html", f"kalendarz/partials/{partial}.html", ctx)


def _wolne_dluzsze(form) -> dict:
    start, koniec = form.termin()
    # TODO(backend): kalendarz.mock.check_conflicts(start, koniec), find_free_ranges(od, ile_dni)
    kolizje = mock.check_conflicts(start, koniec)
    inne = mock.find_free_ranges(start.date(), (koniec.date() - start.date()).days) if kolizje else []
    okresy = [(mock.WolnyTermin(start, koniec), kolizje)] + [o for o in inne if len(o[1]) < len(kolizje)]
    return {"okresy": [{"termin": t, "ostatni_dzien": timezone.localtime(t.koniec) - timedelta(seconds=1), "kolizje": k}
                       for t, k in okresy]}


def _wolne_jednodniowe(form, d) -> dict:
    regula, zadany, propozycja = form.regula(), None, None
    # TODO(backend): kalendarz.mock.find_free_slots(od, do, czas_min, godz_od, godz_do, regula=regula)
    sloty = mock.find_free_slots(d["od"], d["do"], d["czas_trwania"], d["godz_od"], d["godz_do"], regula=regula)
    if d["godzina"]:
        zadany = timezone.make_aware(datetime.combine(d["od"], d["godzina"]))
        # TODO(backend): kalendarz.mock.propose_slot(start, koniec, pomin_ids, regula, do_dnia, godz_od, godz_do)
        propozycja = mock.propose_slot(zadany, zadany + timedelta(minutes=d["czas_trwania"]), regula=regula,
                                       do_dnia=d["do"], godz_od=d["godz_od"], godz_do=d["godz_do"])
    return {"sloty": sloty, "zadany": zadany, "propozycja": propozycja, "regula": regula,
            "parametry": "&" + urlencode({"czas_trwania": d["czas_trwania"], "powtarzaj": d["powtarzaj"]})}


# ------------------------------------------------------------------ dla wszystkich (także niezalogowanych)
# Tylko sprawdzenie terminu (zajęty / wolny, bez tytułów) i zaproszenie na wydarzenie.

def sprawdz(request):
    """Sprawdź, kiedy mam czas: tydzień zajęty / wolny bez żadnych tytułów."""
    ctx = _gosc_tydzien_ctx(request, publiczny=True)
    ctx["url_tygodnia"] = reverse("kalendarz:sprawdz")
    ctx["publiczny"] = True
    return renderuj(request, "kalendarz/gosc/sprawdz.html", "kalendarz/gosc/partials/siatka_tydzien.html", ctx)


def zaproszenie(request):
    """Zaproszenie na wydarzenie (dialog albo strona). POST: sprawdza kolizję z zajętymi blokami
    i zwraca komunikat zapisu. TODO(backend): zapisać propozycję i powiadomić właściciela."""
    form = f.ZaproszenieForm(request.POST if request.method == "POST" else None,
                             initial={"data": request.GET.get("dzien") or None})
    tytul = "Zaproś mnie na wydarzenie"
    if request.method == "POST":
        uwaga = ""
        if form.is_valid():
            start, koniec = form.termin()
            # TODO(backend): kalendarz.mock.get_public_busy(start, end)
            zajety = any(b.start < koniec and start < b.koniec for b in mock.get_public_busy(start.date(), koniec.date()))
            uwaga = ("W tym czasie jestem zajęty — zaproszenie i tak dotrze, odpiszę z inną propozycją."
                     if zajety else "Ten termin jest u mnie wolny.")
        return zapis_stub(request, form, ctx={"w_dialogu": czy_htmx(request), "uwaga_zapisu": uwaga,
                                              "wroc_url": reverse("kalendarz:sprawdz")}, tytul=tytul)
    return dialog(request, "kalendarz/gosc/partials/zaproszenie.html", {"form": form, "tytul": tytul}, tytul)
