"""Widoki modułu jedzenie. Dane i przeliczenia wyłącznie z jedzenie.mock (patrz BACKEND_TODO.md)."""

from datetime import date, timedelta

from django.shortcuts import render
from django.utils import timezone

from wspolne.utils import albo_404, czy_htmx, dialog, fragment, renderuj, zapis_stub

from wspolne import dostep

from . import forms as f
from . import mock


def _int(wartosc, domyslna, minimum, maksimum):
    try:
        return max(minimum, min(maksimum, int(wartosc)))
    except (TypeError, ValueError):
        return domyslna


def _formularz_w_dialogu(request, form_cls, tytul, initial=None):
    form = form_cls(request.POST if request.method == "POST" else None, initial=initial)
    if request.method == "POST":
        return zapis_stub(request, form, ctx={"w_dialogu": czy_htmx(request)}, tytul=tytul)
    return dialog(request, "jedzenie/partials/form_dialog.html", {"form": form, "tytul": tytul}, tytul)


def _poniedzialek(d: date) -> date:
    return d - timedelta(days=d.weekday())


# ------------------------------------------------------------------ start

def index(request):
    if not dostep.jest_wlascicielem(request):
        return _gosc_przepisy(request)
    przepisy = mock.get_recipes()
    dzis = timezone.localdate()
    # TODO(backend): jedzenie.mock.get_meal_plan(), get_expiring(), get_shopping_list()
    ctx = {
        "liczba_przepisow": len(przepisy),
        "dzis_posilki": [p for p in mock.get_meal_plan(_poniedzialek(dzis)) if p.dzien == dzis],
        "zuzyj": mock.get_expiring(),
        "do_kupienia": len([z for z in mock.get_shopping_list() if not z.odhaczona]),
    }
    return render(request, "jedzenie/index.html", ctx)


# ------------------------------------------------------------------ przepisy

def przepisy(request):
    if not dostep.jest_wlascicielem(request):
        return _gosc_przepisy(request)
    q = request.GET.get("q", "")
    wiersze = []
    for p in mock.get_recipes(q):
        _, calosc, porcja = mock.compute_macro(p)
        wiersze.append({"p": p, "porcja": porcja})
    return renderuj(request, "jedzenie/przepisy.html", "jedzenie/partials/przepisy_lista.html", {"wiersze": wiersze, "q": q})


def przepis_dodaj(request):
    wiersze = _int(request.GET.get("wiersze"), 3, 1, 40)
    form = f.PrzepisForm(request.POST if request.method == "POST" else None, wiersze=wiersze)
    ctx = {"wiersze": wiersze, "wiecej": min(wiersze + 3, 40)}
    if request.method == "POST":
        return zapis_stub(request, form, partial_formularza="jedzenie/partials/przepis_form.html", ctx=ctx,
                          tytul="Nowy przepis")
    return render(request, "jedzenie/przepis_dodaj.html", {**ctx, "form": form})


def przepis(request, id):
    if not dostep.jest_wlascicielem(request):
        # TODO(backend): jedzenie.mock.get_shared_recipe(id) — 404 dla nieudostępnionych
        return render(request, "jedzenie/gosc/przepis.html", {"p": albo_404(mock.get_shared_recipe(id))})
    p = albo_404(mock.get_recipe(id))
    pozycje, calosc, porcja = mock.compute_macro(p)
    return render(request, "jedzenie/przepis.html", {
        "p": p, "pozycje": pozycje, "calosc": calosc, "porcja": porcja,
        "wersje": mock.get_recipe_versions(p.id), "makra": mock.NAZWY_MAKR,
    })


def _makro_ctx(p, form, przeliczenie):
    pola = []
    for m in mock.MAKRA:
        pole = form[m]
        pola.append({"pole": pole, "makro": m, "max": f.ZAKRESY[m][1], "suwak_id": f"suwak-{m}"})
    return {"p": p, "form": form, "pola": pola, "przel": przeliczenie, "makra": mock.NAZWY_MAKR,
            "tolerancja": mock.TOLERANCJA_PROC}


def _initial_makro(porcja):
    return {m: getattr(porcja, m) for m in mock.MAKRA} | {"tryb": "calosc"}


def makro(request, id):
    """Zmiana makro: suwaki + pola liczbowe, „Co przeliczać?”, podgląd na żywo, zapis wersji (POST)."""
    p = albo_404(mock.get_recipe(id))
    _, _, porcja = mock.compute_macro(p)
    if request.method == "POST":
        form = f.ZapisWersjiForm(request.POST, przepis=p)
        przel = mock.recalc(p, form.cel(), form.cleaned_data["tryb"], form.cleaned_data.get("wybrane")) if form.is_valid() else None
        ctx = _makro_ctx(p, form, przel)
        if przel is not None:
            ctx["uwaga_zapisu"] = "Oryginał przepisu zostaje bez zmian; zapis tworzy nową wersję."
            if not przel.dokladnie:
                ctx["uwaga_zapisu"] += " Zapisujesz najbliższy wynik (makro różni się od celu)."
        return zapis_stub(request, form, partial_formularza="jedzenie/partials/makro_form.html", ctx=ctx,
                          tytul="Zapis wersji")
    form = f.ZmianaMakroForm(initial=_initial_makro(porcja), przepis=p)
    przel = mock.recalc(p, porcja, "calosc")
    return render(request, "jedzenie/makro.html", _makro_ctx(p, form, przel))


def makro_podglad(request, id):
    """Fragment: podgląd na żywo (nowe gramatury i makro) + „Da się trafić dokładnie?”."""
    p = albo_404(mock.get_recipe(id))
    form = f.ZmianaMakroForm(request.GET, przepis=p)
    przel = None
    if form.is_valid():
        # TODO(backend): jedzenie.mock.recalc(przepis, cel, tryb, wybrane)
        przel = mock.recalc(p, form.cel(), form.cleaned_data["tryb"], form.cleaned_data.get("wybrane"))
    return fragment(request, "jedzenie/partials/podglad.html", _makro_ctx(p, form, przel), "Podgląd przeliczenia")


def produkty(request):
    q = request.GET.get("q", "")
    return renderuj(request, "jedzenie/produkty.html", "jedzenie/partials/produkty_lista.html",
                    {"produkty": mock.get_products(q), "q": q})


# ------------------------------------------------------------------ plan posiłków

def plan(request):
    try:
        od = _poniedzialek(date.fromisoformat(request.GET.get("tydzien", "")))
    except ValueError:
        od = _poniedzialek(timezone.localdate())
    posilki = mock.get_meal_plan(od)
    dni = []
    for i in range(7):
        d = od + timedelta(days=i)
        dni.append({"dzien": d, "posilki": [x for x in posilki if x.dzien == d]})
    ctx = {"dni": dni, "od": od, "do": od + timedelta(days=6), "poprzedni": od - timedelta(days=7),
           "nastepny": od + timedelta(days=7), "zuzyj": mock.get_expiring(), "dzis": timezone.localdate()}
    return renderuj(request, "jedzenie/plan.html", "jedzenie/partials/plan_tydzien.html", ctx)


def plan_dodaj(request):
    dzien = request.GET.get("dzien") or timezone.localdate()
    return _formularz_w_dialogu(request, f.PosilekForm, "Dodaj posiłek do planu", initial={"dzien": dzien})


# ------------------------------------------------------------------ spiżarnia i zakupy

def spizarnia(request):
    miejsce = request.GET.get("miejsce", "")
    partie = mock.get_pantry()
    if miejsce in ("lodówka", "spiżarnia"):
        partie = [x for x in partie if x.lokalizacja == miejsce]
    ctx = {"partie": sorted(partie, key=lambda x: (x.termin is None, x.termin or date.max)),
           "zuzyj": mock.get_expiring(), "miejsce": miejsce}
    return renderuj(request, "jedzenie/spizarnia.html", "jedzenie/partials/spizarnia_lista.html", ctx)


def zakupy(request):
    pozycje = mock.get_shopping_list()
    return render(request, "jedzenie/zakupy.html", {
        "do_kupienia": [z for z in pozycje if not z.odhaczona],
        "kupione": [z for z in pozycje if z.odhaczona],
    })


def zakupy_dodaj(request):
    return _formularz_w_dialogu(request, f.PozycjaZakupowForm, "Dodaj do listy zakupów")


def zakupy_odhacz(request, id):
    """POST: odhaczenie pozycji (atrapa). Po zakupie → nowa partia w MAGAZYNIE, wydatek w FINANSACH."""
    poz = albo_404(next((z for z in mock.get_shopping_list() if z.id == id), None))
    form = f.OdhaczForm(request.POST if request.method == "POST" else None,
                        initial={"pozycja_id": poz.id, "kupione": not poz.odhaczona})
    if request.method == "POST":
        return zapis_stub(request, form, ctx={"w_dialogu": czy_htmx(request)}, tytul="Lista zakupów")
    return dialog(request, "jedzenie/partials/form_dialog.html", {"form": form, "tytul": poz.nazwa}, poz.nazwa)


# ------------------------------------------------------------------ widok gościa
# Dane wyłącznie z get_shared_recipes() / get_shared_recipe() (PrzepisGoscia).

def _gosc_przepisy(request):
    q = request.GET.get("q", "")
    # TODO(backend): jedzenie.mock.get_shared_recipes(q)
    ctx = {"przepisy": mock.get_shared_recipes(q), "q": q}
    return renderuj(request, "jedzenie/gosc/przepisy.html", "jedzenie/gosc/partials/przepisy_lista.html", ctx)
