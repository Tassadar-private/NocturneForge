"""Widoki modułu wiedza. Dane wyłącznie z wiedza.mock (patrz BACKEND_TODO.md)."""

from __future__ import annotations

from datetime import timedelta

from django.shortcuts import render
from django.utils import timezone

from wspolne.utils import albo_404, czy_htmx, dialog, renderuj, zapis_stub

from wspolne import dostep

from . import forms as f
from . import mock

KROKI = [
    ("katalog", "Certyfikat z katalogu"),
    ("zakres", "Zakres i samoocena"),
    ("nauka", "Materiały i sesje"),
    ("probny", "Egzamin próbny"),
    ("rejestracja", "Rejestracja egzaminu"),
    ("wynik", "Wynik"),
]
KROK_ZE_STATUSU = {"planowany": "zakres", "w_nauce": "probny", "zarejestrowany": "wynik", "zdany": "wynik", "niezdany": "wynik"}


def index(request):
    """PROGRAM NAUKI IT: ścieżki + projekty, platformy, runbooki, mapa umiejętności. Gość: portfolio."""
    if not dostep.jest_wlascicielem(request):
        # TODO(backend): wiedza.mock.get_certificate_portfolio()
        return render(request, "wiedza/gosc/portfolio.html", {"certyfikaty": mock.get_certificate_portfolio()})
    ctx = {
        # TODO(backend): wiedza.mock.get_paths(), get_certificates()
        "sciezki": mock.get_paths(),
        "certyfikaty": mock.get_certificates(),
        "statusy": mock.STATUSY_CERT,
    }
    return render(request, "wiedza/index.html", ctx)


def sciezka(request, slug):
    s = albo_404(mock.get_path(slug))
    ctx = {"s": s, "certyfikaty": mock.get_certificates(slug), "statusy": mock.STATUSY_CERT}
    return render(request, "wiedza/sciezka.html", ctx)


def _karta_ctx(c) -> dict:
    zagadnienia = mock.get_topics(c.slug)
    wyniki = mock.get_mock_exam_results(c.slug)
    slabe_dzialy = {w.dzial for w in wyniki if w.wynik < w.prog}
    slabe = [z for z in zagadnienia if z.samoocena <= 2 or z.dzial in slabe_dzialy]
    materialy = mock.get_materials(c.slug)
    po_zag: dict[int, list] = {}
    for m in materialy:
        po_zag.setdefault(m.zagadnienie_id, []).append(m)
    krok = KROK_ZE_STATUSU.get(c.status, "zakres")
    alert_wersji = bool(c.wersja_wycofywana and c.wersja_wycofywana - timezone.localdate() <= timedelta(days=120))
    return {
        "c": c, "statusy": mock.STATUSY_CERT,
        "zagadnienia": zagadnienia, "materialy_po_zag": po_zag,
        "sesje": mock.get_sessions(c.slug), "wyniki": wyniki,
        "gotowy": bool(wyniki) and not slabe_dzialy, "slabe": slabe,
        "kroki": KROKI, "krok": krok, "alert_wersji": alert_wersji,
        "form_samoocena": f.SamoocenaForm(zagadnienia=zagadnienia),
    }


def certyfikat(request, slug):
    """Karta certyfikatu: wersja → zakres → samoocena → materiały → sesje → próbny → gotowy? → rejestracja → wynik."""
    if not dostep.jest_wlascicielem(request):
        # TODO(backend): wiedza.mock.get_portfolio_certificate(slug) — 404 dla niezdanych
        return render(request, "wiedza/gosc/certyfikat.html", {"c": albo_404(mock.get_portfolio_certificate(slug))})
    # TODO(backend): wiedza.mock.get_certificate(slug), get_topics, get_materials, get_sessions, get_mock_exam_results
    c = albo_404(mock.get_certificate(slug))
    return render(request, "wiedza/certyfikat.html", _karta_ctx(c))


def samoocena(request, slug):
    c = albo_404(mock.get_certificate(slug))
    zag = mock.get_topics(slug)
    form = f.SamoocenaForm(request.POST if request.method == "POST" else None, zagadnienia=zag)
    ctx = {"c": c, "form": form}
    if request.method == "POST":
        if form.is_valid():
            slabe = [z.nazwa for z in zag if form.cleaned_data[f"z_{z.id}"] <= 2]
            ctx["uwaga_zapisu"] = ("Słabe zagadnienia (fiszki i laby): " + ", ".join(slabe)) if slabe else "Brak słabych zagadnień."
        return zapis_stub(request, form, ctx=ctx, partial_formularza="wiedza/partials/samoocena_form.html")
    return renderuj(request, "wiedza/certyfikat.html", "wiedza/partials/samoocena_form.html",
                    {**_karta_ctx(c), "form": form})


def _okno(request, slug, form_cls, partial, tytul, **form_kwargs):
    c = albo_404(mock.get_certificate(slug))
    form = form_cls(request.POST if request.method == "POST" else None, **form_kwargs)
    ctx = {"c": c, "form": form, "w_dialogu": czy_htmx(request), "tytul_okna": tytul}
    return c, form, ctx


def sesja(request, slug):
    """Sesje nauki: bloki w kalendarzu."""
    c, form, ctx = _okno(request, slug, f.SesjaForm, "wiedza/partials/okno_form.html", "Zaplanuj sesję nauki")
    ctx["akcja_url"] = request.path
    if request.method == "POST":
        return zapis_stub(request, form, ctx=ctx, partial_formularza="wiedza/partials/okno_form.html")
    return dialog(request, "wiedza/partials/okno_form.html", ctx, ctx["tytul_okna"])


def egzamin_probny(request, slug):
    dzialy = list(dict.fromkeys(z.dzial for z in mock.get_topics(slug)))
    c, form, ctx = _okno(request, slug, f.EgzaminProbnyForm, "", "Wynik egzaminu próbnego", dzialy=dzialy)
    ctx["akcja_url"] = request.path
    if request.method == "POST":
        if form.is_valid():
            ponizej = [dz for i, dz in enumerate(dzialy) if form.cleaned_data[f"d_{i}"] < c.prog_zdania]
            ctx["uwaga_zapisu"] = (
                "Gotowy? Nie — słabe działy: " + ", ".join(ponizej) + ". Dodaj fiszki i laby, zaplanuj sesje."
                if ponizej else "Gotowy? Tak — można rejestrować egzamin."
            )
        return zapis_stub(request, form, ctx=ctx, partial_formularza="wiedza/partials/okno_form.html")
    return dialog(request, "wiedza/partials/okno_form.html", ctx, ctx["tytul_okna"])


def rejestracja(request, slug):
    c, form, ctx = _okno(request, slug, f.RejestracjaForm, "", "Rejestracja egzaminu")
    ctx["akcja_url"] = request.path
    if request.method == "POST":
        if form.is_valid():
            ctx["uwaga_zapisu"] = f"Egzamin trafi do kalendarza: {timezone.localtime(form.cleaned_data['termin']):%d.%m.%Y %H:%M}."
        return zapis_stub(request, form, ctx=ctx, partial_formularza="wiedza/partials/okno_form.html")
    return dialog(request, "wiedza/partials/okno_form.html", ctx, ctx["tytul_okna"])


def wynik(request, slug):
    """Wynik → zdany: certyfikat (ważność, odznaka, odnowienie) / niezdany: raport z terminem poprawki."""
    c = albo_404(mock.get_certificate(slug))
    c, form, ctx = _okno(request, slug, f.WynikForm, "", "Wynik egzaminu", prog=c.prog_zdania)
    ctx["akcja_url"] = request.path
    if request.method == "POST":
        if form.is_valid():
            if form.cleaned_data["wynik"] == "zdany":
                ctx["uwaga_zapisu"] = "Certyfikat: przypomnienia o odnowieniu i wpis do mapy umiejętności."
            else:
                ctx["uwaga_zapisu"] = (f"Raport: poprawka {form.cleaned_data['termin_poprawki']:%d.%m.%Y}. "
                                       "Słabe zagadnienia wracają do fiszek i labów.")
        return zapis_stub(request, form, ctx=ctx, partial_formularza="wiedza/partials/okno_form.html")
    return dialog(request, "wiedza/partials/okno_form.html", ctx, ctx["tytul_okna"])


def umiejetnosci(request):
    # TODO(backend): wiedza.mock.get_skill_map()
    return render(request, "wiedza/umiejetnosci.html", {"umiejetnosci": mock.get_skill_map()})


def dowod(request):
    nazwy = [u.nazwa for u in mock.get_skill_map()]
    form = f.DowodForm(request.POST if request.method == "POST" else None, umiejetnosci=nazwy)
    ctx = {"form": form, "w_dialogu": czy_htmx(request), "tytul_okna": "Dodaj dowód umiejętności", "akcja_url": request.path}
    if request.method == "POST":
        return zapis_stub(request, form, ctx=ctx, partial_formularza="wiedza/partials/okno_form.html")
    return dialog(request, "wiedza/partials/okno_form.html", ctx, ctx["tytul_okna"])


def platformy(request):
    # TODO(backend): wiedza.mock.get_practice_platforms()
    return render(request, "wiedza/platformy.html", {"platformy": mock.get_practice_platforms()})


def homelab(request):
    # TODO(backend): wiedza.mock.get_homelab_projects()
    return render(request, "wiedza/homelab.html", {"projekty": mock.get_homelab_projects()})


def runbooki(request):
    # TODO(backend): wiedza.mock.get_runbooks()
    return render(request, "wiedza/runbooki.html", {"runbooki": mock.get_runbooks()})


def runbook(request, id):
    r = albo_404(mock.get_runbook(id))
    return dialog(request, "wiedza/partials/runbook.html", {"r": r}, r.tytul)


def runbook_dodaj(request):
    """Wiedza z pracy: incydent → runbook."""
    form = f.RunbookForm(request.POST if request.method == "POST" else None)
    ctx = {"form": form, "w_dialogu": czy_htmx(request), "tytul_okna": "Nowy runbook", "akcja_url": request.path}
    if request.method == "POST":
        return zapis_stub(request, form, ctx=ctx, partial_formularza="wiedza/partials/okno_form.html")
    return dialog(request, "wiedza/partials/okno_form.html", ctx, ctx["tytul_okna"])
