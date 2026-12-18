"""Widoki modułu biblioteka. Dane wyłącznie z biblioteka.mock (patrz BACKEND_TODO.md)."""

from __future__ import annotations

from django.http import Http404
from django.shortcuts import render

from wspolne.utils import albo_404, czy_htmx, dialog, renderuj, zapis_stub

from wspolne import dostep

from . import forms as f
from . import mock

NAZWY_KAT = {"ksiazki": "Książki i komiksy", "filmy": "Filmy i seriale", "gry": "Gry"}


def _wspolne(ctx=None) -> dict:
    return {"typy": mock.TYPY, "statusy": mock.STATUSY, "priorytety": mock.PRIORYTETY, **(ctx or {})}


def index(request):
    """BIBLIOTEKA: trzy kategorie, w trakcie, statystyki. Gość: „Co już mam”."""
    if not dostep.jest_wlascicielem(request):
        return _gosc_index(request)
    ctx = _wspolne({
        # TODO(backend): biblioteka.mock.get_in_progress(kategoria)
        "kategorie": [(k, NAZWY_KAT[k], mock.get_in_progress(k), len(mock.get_items(mock.KATEGORIE[k])))
                      for k in ("ksiazki", "filmy", "gry")],
    })
    return render(request, "biblioteka/index.html", ctx)


def lista(request, kategoria):
    """Lista pozycji kategorii z filtrem statusu."""
    if kategoria not in mock.KATEGORIE:
        raise Http404
    status = request.GET.get("status") or None
    if status and status not in mock.STATUSY:
        status = None
    ctx = _wspolne({
        "kategoria": kategoria, "nazwa_kat": NAZWY_KAT[kategoria], "status_akt": status or "",
        # TODO(backend): biblioteka.mock.get_items(typy, status)
        "pozycje": mock.get_items(mock.KATEGORIE[kategoria], status),
    })
    return renderuj(request, "biblioteka/lista.html", "biblioteka/partials/lista_pozycji.html", ctx)


def pozycja(request, id):
    p = albo_404(mock.get_item(id))
    return dialog(request, "biblioteka/partials/pozycja.html", _wspolne({"p": p}), p.tytul)


def postep(request, id):
    p = albo_404(mock.get_item(id))
    form = f.PostepForm(request.POST if request.method == "POST" else None, pozycja=p)
    ctx = {"p": p, "form": form, "w_dialogu": czy_htmx(request)}
    if request.method == "POST":
        if form.is_valid() and p.typ == "serial" and p.zakonczony is False:
            ctx["uwaga_zapisu"] = "Śledzenie nowych odcinków: backend (TMDB)."
        return zapis_stub(request, form, ctx=ctx, partial_formularza="biblioteka/partials/postep_form.html")
    return dialog(request, "biblioteka/partials/postep_form.html", ctx, p.tytul)


# ---------------------------------------------------------------- dodawanie

def dodaj_ksiazke(request):
    form = f.KsiazkaForm(request.POST if request.method == "POST" else None)
    ctx = {"form": form, "kategoria": "ksiazki", "naglowek_strony": "Dodaj książkę lub komiks"}
    if request.method == "POST":
        return zapis_stub(request, form, ctx=ctx)
    return render(request, "biblioteka/dodaj.html", ctx)


def dodaj_ekran(request):
    """Decyzja: film czy serial?"""
    return render(request, "biblioteka/dodaj_ekran.html", {"kategoria": "filmy"})


def dodaj_film(request):
    form = f.FilmForm(request.POST if request.method == "POST" else None)
    ctx = {"form": form, "kategoria": "filmy", "naglowek_strony": "Dodaj film", "krok_decyzji": "film"}
    if request.method == "POST":
        return zapis_stub(request, form, ctx=ctx)
    return render(request, "biblioteka/dodaj.html", ctx)


def dodaj_serial(request):
    form = f.SerialForm(request.POST if request.method == "POST" else None)
    ctx = {"form": form, "kategoria": "filmy", "naglowek_strony": "Dodaj serial", "krok_decyzji": "serial"}
    if request.method == "POST":
        return zapis_stub(request, form, ctx=ctx)
    return render(request, "biblioteka/dodaj.html", ctx)


def dodaj_gre(request):
    form = f.GraForm(request.POST if request.method == "POST" else None)
    ctx = {"form": form, "kategoria": "gry", "naglowek_strony": "Dodaj grę"}
    if request.method == "POST":
        return zapis_stub(request, form, ctx=ctx)
    return render(request, "biblioteka/dodaj.html", ctx)


# ---------------------------------------------------------------- szukanie

def _int(v):
    return v if v else None


def szukaj_ksiazek(request):
    form = f.SzukajKsiazekForm(request.GET or None)
    wyniki = mock.get_items(mock.KATEGORIE["ksiazki"])
    if form.is_bound and form.is_valid():
        d = form.cleaned_data
        # TODO(backend): biblioteka.mock.search_books(autor, gatunek, seria, strony_max)
        wyniki = mock.search_books(d["autor"], d["gatunek"], d["seria"], _int(d["strony_max"]))
    ctx = _wspolne({"form": form, "wyniki": wyniki, "kategoria": "ksiazki", "tytul": "Szukaj książek",
                    "akcja": "biblioteka:szukaj_ksiazek"})
    return renderuj(request, "biblioteka/szukaj.html", "biblioteka/partials/wyniki.html", ctx)


def szukaj_ekran(request):
    """Szukanie filmów/seriali: przełącznik film / serial / oba zmienia filtry i wyniki (HTMX)."""
    form = f.SzukajEkranForm(request.GET or None)
    rodzaj = "oba"
    wyniki = mock.get_items(mock.KATEGORIE["filmy"])
    if form.is_bound and form.is_valid():
        d = form.cleaned_data
        rodzaj = d["rodzaj"] or "oba"
        # TODO(backend): biblioteka.mock.search_screen(rodzaj, ...)
        wyniki = mock.search_screen(rodzaj, d["gatunek"], d["gdzie"], _int(d["rok_od"]), _int(d["dlugosc_max"]),
                                    d["obsada"], _int(d["sezony_max"]), d["zakonczony"])
    ctx = _wspolne({"form": form, "wyniki": wyniki, "rodzaj": rodzaj, "kategoria": "filmy"})
    return renderuj(request, "biblioteka/szukaj_ekran.html", "biblioteka/partials/szukaj_ekran_wnetrze.html", ctx)


def szukaj_gier(request):
    form = f.SzukajGierForm(request.GET or None)
    wyniki = mock.get_items(("gra",))
    if form.is_bound and form.is_valid():
        d = form.cleaned_data
        # TODO(backend): biblioteka.mock.search_games(platforma, gatunek, czas_max, tryb)
        wyniki = mock.search_games(d["platforma"], d["gatunek"], _int(d["czas_max"]), d["tryb"])
    ctx = _wspolne({"form": form, "wyniki": wyniki, "kategoria": "gry", "tytul": "Szukaj gier",
                    "akcja": "biblioteka:szukaj_gier"})
    return renderuj(request, "biblioteka/szukaj.html", "biblioteka/partials/wyniki.html", ctx)


# ---------------------------------------------------------------- polecanie i statystyki

def polecanie(request):
    if not dostep.jest_wlascicielem(request):
        return _gosc_polecanie(request)
    form = f.PolecanieForm(request.GET or None)
    wyniki = None
    if form.is_bound and form.is_valid():
        d = form.cleaned_data
        # TODO(backend): biblioteka.mock.get_recommendations(dla_kogo, kategoria, gatunek)
        wyniki = mock.get_recommendations(d["dla_kogo"], d["kategoria"], d["gatunek"])
    ctx = _wspolne({"form": form, "wyniki": wyniki, "dla_kogo": form.cleaned_data.get("dla_kogo") if wyniki is not None else ""})
    return renderuj(request, "biblioteka/polecanie.html", "biblioteka/partials/polecanie_wyniki.html", ctx)


def statystyki(request):
    # TODO(backend): biblioteka.mock.get_stats()
    return render(request, "biblioteka/statystyki.html", {"statystyki": mock.get_stats()})


# ------------------------------------------------------------------ widok gościa
# Dane wyłącznie z get_owned_titles() / get_guest_recommendations() (TytulGoscia).

def _gosc_index(request):
    kategoria = request.GET.get("kategoria") or None
    if kategoria not in mock.KATEGORIE:
        kategoria = None
    ctx = {
        # TODO(backend): biblioteka.mock.get_owned_titles(kategoria)
        "tytuly": mock.get_owned_titles(kategoria),
        "kategoria": kategoria or "",
        "nazwy_kat": NAZWY_KAT,
        "typy": mock.TYPY,
    }
    return renderuj(request, "biblioteka/gosc/index.html", "biblioteka/gosc/partials/tytuly.html", ctx)


def _gosc_polecanie(request):
    form = f.PolecanieGosciaForm(request.GET or None)
    wyniki = None
    if form.is_bound and form.is_valid():
        d = form.cleaned_data
        # TODO(backend): biblioteka.mock.get_guest_recommendations(kategoria, gatunek)
        wyniki = mock.get_guest_recommendations(d["kategoria"], d["gatunek"])
    ctx = {"form": form, "wyniki": wyniki, "typy": mock.TYPY}
    return renderuj(request, "biblioteka/gosc/polecanie.html", "biblioteka/gosc/partials/polecanie_wyniki.html", ctx)
