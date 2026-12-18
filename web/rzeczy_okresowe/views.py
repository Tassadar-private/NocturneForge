"""Widoki rzeczy okresowych. Dane wyłącznie z rzeczy_okresowe.mock (patrz BACKEND_TODO.md)."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from django.http import Http404
from django.shortcuts import render
from django.utils import timezone

from wspolne.utils import albo_404, czy_htmx, dialog, fragment, renderuj, zapis_stub

from . import forms as f
from . import mock


def index(request):
    """Dziś i zaległe (wszystkie kategorie) + najbliższe."""
    ctx = {
        # TODO(backend): rzeczy_okresowe.mock.get_today_and_overdue(), get_upcoming(dni)
        "dzis_zalegle": mock.get_today_and_overdue(),
        "najblizsze": mock.get_upcoming(30),
        "kategorie": mock.KATEGORIE,
        "rodzaje": mock.RODZAJE,
        "dawki": mock.get_dose_schedule(),
    }
    return render(request, "rzeczy_okresowe/index.html", ctx)


def zadanie(request, id):
    z = albo_404(mock.get_task(id))
    ctx = {"z": z, "historia": mock.get_task_history(id), "kategorie": mock.KATEGORIE, "rodzaje": mock.RODZAJE,
           "wyniki": mock.WYNIKI}
    return dialog(request, "rzeczy_okresowe/partials/zadanie.html", ctx, z.nazwa)


def akcja(request, id):
    """Akcja: zrobione → następny termin; przełóż → nowa data; pomiń → zapis w historii → następny termin."""
    z = albo_404(mock.get_task(id))
    form = f.AkcjaForm(request.POST if request.method == "POST" else None)
    ctx = {"z": z, "form": form, "w_dialogu": czy_htmx(request)}
    if request.method == "POST":
        if form.is_valid():
            a = form.cleaned_data["akcja"]
            if a in ("zrobione", "pomin"):
                # TODO(backend): rzeczy_okresowe.mock.compute_next_due(zadanie_id, wykonano)
                nastepny = mock.compute_next_due(z.id, timezone.localdate())
                ctx["uwaga_zapisu"] = (
                    ("Pominięcie trafi do historii. " if a == "pomin" else "")
                    + f"Następny termin (liczony według rodzaju): {nastepny:%d.%m.%Y}."
                )
            else:
                ctx["uwaga_zapisu"] = f"Nowa data: {form.cleaned_data['nowa_data']:%d.%m.%Y}."
        return zapis_stub(request, form, ctx=ctx, partial_formularza="rzeczy_okresowe/partials/akcja_form.html")
    return dialog(request, "rzeczy_okresowe/partials/akcja_form.html", ctx, z.nazwa)


# ---------------------------------------------------------------- dodawanie (kroki)

def dodaj(request):
    """Krok 1: kategoria."""
    return render(request, "rzeczy_okresowe/dodaj_kategoria.html", {"kategorie": mock.KATEGORIE})


def dodaj_rodzaj(request, kategoria):
    """Krok 2: rodzaj powtarzania."""
    if kategoria not in mock.KATEGORIE:
        raise Http404("Nieznana kategoria.")
    return render(request, "rzeczy_okresowe/dodaj_rodzaj.html",
                  {"kategoria": kategoria, "nazwa_kategorii": mock.KATEGORIE[kategoria], "rodzaje": mock.RODZAJE})


def dodaj_form(request, kategoria, rodzaj):
    """Krok 3: reguła + przypomnienia + powiązania → zapis."""
    if kategoria not in mock.KATEGORIE or rodzaj not in f.FORMULARZE:
        raise Http404("Nieznana kategoria lub rodzaj.")
    form = f.FORMULARZE[rodzaj](request.POST if request.method == "POST" else None)
    ctx = {"form": form, "kategoria": kategoria, "nazwa_kategorii": mock.KATEGORIE[kategoria],
           "rodzaj": rodzaj, "nazwa_rodzaju": mock.RODZAJE[rodzaj][0]}
    if request.method == "POST":
        ctx["uwaga_zapisu"] = f"Kategoria: {mock.KATEGORIE[kategoria]}, rodzaj: {mock.RODZAJE[rodzaj][0]}."
        return zapis_stub(request, form, ctx=ctx)
    return render(request, "rzeczy_okresowe/dodaj_form.html", ctx)


# ---------------------------------------------------------------- leki

def leki(request):
    ctx = {
        # TODO(backend): rzeczy_okresowe.mock.get_medications(), get_dose_schedule(dzien)
        "leki": mock.get_medications(),
        "dawki": mock.get_dose_schedule(),
    }
    return render(request, "rzeczy_okresowe/leki.html", ctx)


def lek(request, id):
    l = albo_404(mock.get_medication(id))
    ctx = {"lek": l, "historia": mock.get_medication_history(id)}
    return render(request, "rzeczy_okresowe/lek.html", ctx)


def dawka(request, id):
    """Dawka o godzinie → potwierdzenie: przyjęte (zapas −1, mało? zakup/recepta) / później (ponowne przypomnienie)."""
    l = albo_404(mock.get_medication(id))
    godz = f.godzina_z_tekstu(request.GET.get("godz")) or (l.godziny[0] if l.godziny else None)
    form = f.DawkaForm(request.POST if request.method == "POST" else None, initial={"godzina": godz})
    ctx = {"lek": l, "form": form, "w_dialogu": czy_htmx(request)}
    if request.method == "POST":
        if form.is_valid():
            if form.cleaned_data["decyzja"] == "przyjete":
                zostanie = l.zapas_szt - l.dawka_szt
                ctx["uwaga_zapisu"] = f"Zapas po przyjęciu: {zostanie} szt."
                if (zostanie // max(l.dzienne_zuzycie, 1)) <= 7:
                    ctx["uwaga_zapisu"] += " Mało — dodaj do zakupów albo poproś o receptę."
            else:
                ctx["uwaga_zapisu"] = f"Ponowne przypomnienie za {form.cleaned_data.get('za_ile_min') or 30} min."
        return zapis_stub(request, form, ctx=ctx, partial_formularza="rzeczy_okresowe/partials/dawka_form.html")
    return dialog(request, "rzeczy_okresowe/partials/dawka_form.html", ctx, l.etykieta)


# ---------------------------------------------------------------- szablony

def szablony(request):
    return render(request, "rzeczy_okresowe/szablony.html", {"szablony": mock.get_trip_templates()})


def szablon(request, id):
    """Szablon → data wyjazdu → zadania względne (X dni przed/po) → checklista pakowania."""
    s = albo_404(mock.get_trip_template(id))
    form = f.SzablonDataForm(request.GET if request.GET.get("data") else None,
                             initial={"data": timezone.localdate() + timedelta(days=14)})
    plan = []
    if form.is_bound and form.is_valid():
        d0 = form.cleaned_data["data"]
        plan = [(d0 + timedelta(days=z.dni), z) for z in sorted(s.zadania, key=lambda z: z.dni)]
    ctx = {"s": s, "form": form, "plan": plan}
    return renderuj(request, "rzeczy_okresowe/szablon.html", "rzeczy_okresowe/partials/plan_szablonu.html", ctx)


# ---------------------------------------------------------------- nawyki i koszty

def nawyki(request):
    dni = ["pn", "wt", "śr", "cz", "pt", "sb", "nd"]
    # TODO(backend): rzeczy_okresowe.mock.get_habits()
    nawyki_lista = [(n, list(zip(dni, n.dni))) for n in mock.get_habits()]
    return render(request, "rzeczy_okresowe/nawyki.html", {"nawyki": nawyki_lista})


def nawyk_dodaj(request):
    form = f.NawykForm(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        return zapis_stub(request, form, ctx={"w_dialogu": czy_htmx(request)},
                          partial_formularza="rzeczy_okresowe/partials/nawyk_form.html")
    return dialog(request, "rzeczy_okresowe/partials/nawyk_form.html", {"form": form}, "Nowy nawyk")


def koszty(request):
    rok_dzis = timezone.localdate().year
    form = f.KosztyForm(request.GET if request.GET.get("rok") else None, initial={"rok": rok_dzis})
    rok = form.cleaned_data["rok"] if form.is_bound and form.is_valid() else rok_dzis
    # TODO(backend): rzeczy_okresowe.mock.get_annual_costs(rok)
    pozycje = mock.get_annual_costs(rok)
    sumy: dict[str, Decimal] = defaultdict(Decimal)
    for p in pozycje:
        sumy[p.kategoria] += p.kwota
    razem = sum(sumy.values(), Decimal("0"))
    maks = max(sumy.values(), default=Decimal("1")) or Decimal("1")
    ctx = {
        "form": form, "rok": rok, "pozycje": pozycje, "razem": razem, "kategorie": mock.KATEGORIE,
        "sumy": sorted(((mock.KATEGORIE[k], v, int(100 * v / maks)) for k, v in sumy.items()), key=lambda x: -x[1]),
    }
    return renderuj(request, "rzeczy_okresowe/koszty.html", "rzeczy_okresowe/partials/koszty_tabela.html", ctx)
