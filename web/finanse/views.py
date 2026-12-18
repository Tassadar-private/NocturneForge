"""Widoki modułu finanse. Dane wyłącznie z finanse.mock (patrz BACKEND_TODO.md)."""

from __future__ import annotations

from django.http import Http404
from django.shortcuts import render
from django.utils import timezone

from wspolne.utils import czy_htmx, dialog, renderuj, zapis_stub

from . import forms as f
from . import mock

DIALOG_FORM = "finanse/partials/dialog_formularz.html"

FORMULARZE = {
    "transakcja": (f.TransakcjaForm, "Nowa transakcja"),
    "subskrypcja": (f.SubskrypcjaForm, "Nowa subskrypcja"),
    "vps": (f.BudzetVPSForm, "Budżet VPS"),
    "cel": (f.CelOszczednosciowyForm, "Nowy cel oszczędnościowy"),
}


def _m(request) -> dict:
    m = mock.miesiac_klucz(request.GET.get("m"))
    return {"m": m, "m_nazwa": mock.miesiac_nazwa(m), "m_poprz": mock.miesiac_przesun(m, -1),
            "m_nast": mock.miesiac_przesun(m, 1)}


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
    ctx = _m(request)
    ctx.update({"s": mock.get_month_summary(ctx["m"]), "vps": mock.get_vps_cost(ctx["m"]),
                "cele": mock.get_savings_goals(), "ostatnie": mock.get_transactions(ctx["m"])[:6], "typy": mock.TYPY})
    return render(request, "finanse/index.html", ctx)


def przychody(request):
    ctx = _m(request)
    lista = mock.get_income(ctx["m"])
    ctx.update({"przychody": lista, "suma": sum((t.kwota for t in lista), mock.D(0))})
    return renderuj(request, "finanse/przychody.html", "finanse/partials/przychody.html", ctx)


def budzet(request):
    ctx = _m(request)
    if request.method == "POST":
        m = mock.miesiac_klucz(request.POST.get("miesiac"))
        form = f.BudzetForm(request.POST, budzet=mock.get_budget(m))
        return zapis_stub(request, form, partial_formularza="finanse/partials/budzet_form.html", ctx={"m": m},
                          tytul="Budżet")
    b = mock.get_budget(ctx["m"])
    ctx.update({"budzet": b, "form": f.BudzetForm(initial={"miesiac": ctx["m"]}, budzet=b),
                "plan": sum((x.plan for x in b), mock.D(0)), "wykonanie": sum((x.wykonanie for x in b), mock.D(0))})
    return renderuj(request, "finanse/budzet.html", "finanse/partials/budzet.html", ctx)


def stale(request):
    ctx = _m(request)
    lista = mock.get_fixed_expenses(ctx["m"])
    ctx.update({"wydatki": lista, "suma": sum((t.kwota for t in lista), mock.D(0)), "zrodla": mock.ZRODLA,
                "subskrypcje": mock.get_subscriptions(), "vps": mock.get_vps_cost(ctx["m"])})
    return render(request, "finanse/stale.html", ctx)


def subskrypcje(request):
    lista = mock.get_subscriptions()
    return render(request, "finanse/subskrypcje.html", {
        "subskrypcje": lista, "miesiecznie": sum((s.miesiecznie for s in lista), mock.D(0))})


def vps(request):
    ctx = _m(request)
    v = mock.get_vps_cost(ctx["m"])
    historia = mock.get_vps_history(ctx["m"])
    ctx.update({"vps": v, "historia": historia, "max_hist": max([k for _, k in historia] + [v.budzet])})
    return render(request, "finanse/vps.html", ctx)


def zmienne(request):
    ctx = _m(request)
    kategoria = request.GET.get("kategoria") or None
    if kategoria not in mock.get_categories():
        kategoria = None
    lista = [t for t in mock.get_variable_expenses(ctx["m"]) if not kategoria or t.kategoria == kategoria]
    magazyn = mock.get_store_purchases(ctx["m"])
    ctx.update({"wydatki": lista, "suma": sum((t.kwota for t in lista), mock.D(0)), "kategorie": mock.get_categories(),
                "wybrana": kategoria or "", "zrodla": mock.ZRODLA,
                "magazyn": magazyn, "magazyn_suma": sum((t.kwota for t in magazyn), mock.D(0))})
    return renderuj(request, "finanse/zmienne.html", "finanse/partials/zmienne_lista.html", ctx)


def oszczednosci(request):
    return render(request, "finanse/oszczednosci.html", {"cele": mock.get_savings_goals()})


def miesiac(request):
    ctx = _m(request)
    ctx["s"] = mock.get_month_summary(ctx["m"])
    return renderuj(request, "finanse/miesiac.html", "finanse/partials/miesiac.html", ctx)


def rok(request):
    try:
        r = int(request.GET.get("r", ""))
        if not 2000 <= r <= 2100:
            raise ValueError
    except ValueError:
        r = timezone.localdate().year
    return render(request, "finanse/rok.html", {"y": mock.get_year_summary(r), "r_poprz": r - 1, "r_nast": r + 1})


def transakcje(request):
    ctx = _m(request)
    typ = request.GET.get("typ") or None
    if typ not in mock.TYPY:
        typ = None
    zrodlo = request.GET.get("zrodlo") or None
    if zrodlo not in mock.ZRODLA:
        zrodlo = None
    ctx.update({"transakcje": mock.get_transactions(ctx["m"], typ=typ, zrodlo=zrodlo), "typy": mock.TYPY,
                "zrodla": mock.ZRODLA, "wybrany_typ": typ or "", "wybrane_zrodlo": zrodlo or ""})
    return renderuj(request, "finanse/transakcje.html", "finanse/partials/transakcje_lista.html", ctx)


def transakcja_dodaj(request):
    form = f.TransakcjaForm(request.POST if request.method == "POST" else None,
                            request.FILES if request.method == "POST" else None,
                            initial=request.GET.dict() or None)
    if request.method == "POST":
        return zapis_stub(request, form, tytul="Transakcja")
    return render(request, "finanse/transakcja_dodaj.html", {"form": form})
