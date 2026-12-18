"""Widoki modułu praca. Dane wyłącznie z praca.mock (patrz BACKEND_TODO.md)."""

from __future__ import annotations

from django.http import Http404
from django.shortcuts import render

from wspolne.utils import albo_404, czy_htmx, dialog, renderuj, zapis_stub

from . import forms as f
from . import mock

DIALOG_FORM = "praca/partials/dialog_formularz.html"

FORMULARZE = {
    "zgloszenie": (f.ZgloszenieForm, "Nowe zgłoszenie"),
    "runbook": (f.RunbookForm, "Nowy runbook"),
    "cv": (f.WersjaCVForm, "Nowa wersja CV"),
}


def formularz(request, klucz):
    """Uniwersalne okno z formularzem (GET: initial z ?pole=, POST: zapis-atrapa)."""
    if klucz not in FORMULARZE:
        raise Http404("Nieznany formularz.")
    form_cls, tytul = FORMULARZE[klucz]
    ctx = {"tytul": tytul, "w_dialogu": czy_htmx(request)}
    if request.method == "POST":
        return zapis_stub(request, form_cls(request.POST, request.FILES), partial_formularza=DIALOG_FORM, ctx=ctx, tytul=tytul)
    return dialog(request, DIALOG_FORM, {**ctx, "form": form_cls(initial=request.GET.dict())}, tytul)


def index(request):
    ctx = {
        "obszary": mock.get_areas(),
        "otwarte": [z for z in mock.get_tickets() if z.status != "zrobione"],
        "kursy": mock.get_courses(),
        "aplikacje": mock.get_applications(),
        "statusy": mock.STATUSY_APLIKACJI,
    }
    return render(request, "praca/index.html", ctx)


# ---------------------------------------------------------------- R2M

def r2m(request):
    obszar = request.GET.get("obszar") or None
    if obszar and not mock.get_area(obszar):
        obszar = None
    # TODO(backend): praca.mock.get_areas(), get_tickets(obszar)
    ctx = {"obszary": mock.get_areas(), "zgloszenia": mock.get_tickets(obszar), "wybrany": obszar or "",
           "liczniki": {a.slug: sum(1 for z in mock.get_tickets(a.slug) if z.status != "zrobione") for a in mock.get_areas()}}
    return renderuj(request, "praca/r2m.html", "praca/partials/zgloszenia_lista.html", ctx)


def zgloszenie(request, id):
    z = albo_404(mock.get_ticket(id))
    ctx = {"z": z, "obszar": mock.get_area(z.obszar), "runbook": mock.get_runbook(z.runbook_id) if z.runbook_id else None}
    return dialog(request, "praca/partials/zgloszenie.html", ctx, z.tytul)


def runbooki(request):
    return render(request, "praca/runbooki.html", {"runbooki": mock.get_runbooks(),
                                                   "obszary": {a.slug: a for a in mock.get_areas()}})


def runbook(request, id):
    r = albo_404(mock.get_runbook(id))
    return render(request, "praca/runbook.html", {"r": r, "obszar": mock.get_area(r.obszar)})


def rozwoj(request):
    return render(request, "praca/rozwoj.html", {"kursy": mock.get_courses()})


# ---------------------------------------------------------------- szukanie pracy

def szukanie(request):
    ctx = {"cv": mock.get_cv_versions(), "aplikacje": mock.get_applications(), "statusy": mock.STATUSY_APLIKACJI}
    return render(request, "praca/szukanie.html", ctx)


def cv(request):
    wersje = mock.get_cv_versions()
    uzycia = {c.id: [a for a in mock.get_applications() if a.wersja_cv_id == c.id] for c in wersje}
    return render(request, "praca/cv.html", {"wersje": wersje, "uzycia": uzycia})


def aplikacje(request):
    status = request.GET.get("status") or None
    if status not in mock.STATUSY_APLIKACJI:
        status = None
    ctx = {"aplikacje": mock.get_applications(status), "statusy": mock.STATUSY_APLIKACJI, "wybrany": status or "",
           "cv": {c.id: c for c in mock.get_cv_versions()}}
    return renderuj(request, "praca/aplikacje.html", "praca/partials/aplikacje_lista.html", ctx)


def aplikacja(request, id):
    a = albo_404(mock.get_application(id))
    ctx = {"a": a, "cv": mock.get_cv_version(a.wersja_cv_id), "statusy": mock.STATUSY_APLIKACJI,
           "formy": mock.FORMY_UMOWY,
           # Stawki godzinowe (B2B freelance) nie są przeliczane na miesięczne netto.
           "netto_podanej": mock.net_from_gross(a.podana_kwota, a.umowa)
           if a.podana_kwota and a.podana_kwota > 1000 else None,
           "rynek": mock.get_market_ranges()}
    return render(request, "praca/aplikacja.html", ctx)


def aplikacja_nowa(request):
    form = f.AplikacjaForm(request.POST if request.method == "POST" else None,
                           request.FILES if request.method == "POST" else None)
    if request.method == "POST":
        return zapis_stub(request, form, tytul="Nowa aplikacja")
    return render(request, "praca/aplikacja_nowa.html", {"form": form})


def celowanie(request):
    """W jaką ofertę celować: minimum, forma umowy, widełki rynkowe → kwota docelowa → ile podać."""
    minimum = mock.get_my_minimum()
    dane = request.GET if request.GET.get("koszty_zycia") else None
    poczatkowe = {"koszty_zycia": minimum.koszty_zycia, "obecne_netto": minimum.obecne_netto,
                  "bufor": minimum.bufor_procent, "stanowisko": "DevOps Engineer|mid", "forma": "UoP", "narzut": 10}
    form = f.CelowanieForm(dane or poczatkowe)
    wynik = None
    if form.is_valid():
        d = form.cleaned_data
        mini = mock.MojeMinimum(d["koszty_zycia"], d["obecne_netto"], d["bufor"])
        # TODO(backend): praca.mock.target_salary(...), opening_amount(...)
        wynik = mock.target_salary(mini, form.mediana(), d["forma"], d.get("oczekiwane_netto"))
        wynik["ile_podac"] = mock.opening_amount(wynik["cel_brutto"], d["narzut"])
        wynik["forma"] = mock.FORMY_UMOWY[d["forma"]]
        wynik["mediana"] = form.mediana()
    ctx = {"form": form, "wynik": wynik, "rynek": mock.get_market_ranges(), "minimum": minimum}
    return renderuj(request, "praca/celowanie.html", "praca/partials/celowanie_wynik.html", ctx)
