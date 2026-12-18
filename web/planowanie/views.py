"""Widoki modułu planowanie. Dane wyłącznie z planowanie.mock (patrz BACKEND_TODO.md)."""

from __future__ import annotations

from datetime import date, timedelta

from django.http import Http404
from django.shortcuts import render
from django.utils import timezone

from wspolne.utils import albo_404, czy_htmx, dialog, renderuj, zapis_stub

from . import forms as f
from . import mock

DIALOG_FORM = "planowanie/partials/dialog_formularz.html"

# klucz → (klasa formularza, tytuł okna)
FORMULARZE = {
    "cel": (f.CelForm, "Nowy cel"),
    "zadanie": (f.ZadanieForm, "Nowe zadanie"),
    "inbox": (f.InboxForm, "Dodaj do inboxu"),
    "oferta": (f.OfertaForm, "Oferta z innego źródła"),
    "odrzuc": (f.OdrzucForm, "Odrzuć ofertę"),
    "followup": (f.FollowupForm, "Follow-up"),
    "etap": (f.EtapForm, "Nowy etap rekrutacji"),
    "odmowa": (f.OdmowaForm, "Odmowa: czego zabrakło"),
    "negocjacje": (f.NegocjacjeForm, "Negocjacje"),
    "decyzja": (f.DecyzjaForm, "Decyzja"),
}


def _pn(request) -> date:
    dzis = timezone.localdate()
    try:
        d = date.fromisoformat(request.GET.get("od", "")) if request.GET.get("od") else dzis
    except ValueError:
        d = dzis
    return d - timedelta(days=d.weekday())


def formularz(request, klucz):
    """Uniwersalne okno z formularzem. GET: pusty formularz (initial z ?pole=); POST: zapis-atrapa."""
    if klucz not in FORMULARZE:
        raise Http404("Nieznany formularz.")
    form_cls, tytul = FORMULARZE[klucz]
    ctx = {"tytul": tytul, "w_dialogu": czy_htmx(request)}
    if request.method == "POST":
        form = form_cls(request.POST, request.FILES)
        return zapis_stub(request, form, partial_formularza=DIALOG_FORM, ctx=ctx, tytul=tytul)
    form = form_cls(initial=request.GET.dict())
    return dialog(request, DIALOG_FORM, {**ctx, "form": form}, tytul)


# ------------------------------------------------------------------ planowanie

def index(request):
    # TODO(backend): planowanie.mock.get_tasks("dzis"), get_inbox(), get_recruitments()
    ctx = {
        "dzis": mock.get_tasks("dzis"),
        "inbox": mock.get_inbox(),
        "rekrutacje": mock.get_recruitments(),
        "cele_roczne": mock.get_goals("rok"),
    }
    return render(request, "planowanie/index.html", ctx)


def cele(request):
    # TODO(backend): planowanie.mock.get_goals()
    wszystkie = mock.get_goals()
    drzewo = [
        {"cel": r, "dzieci": [
            {"cel": k, "dzieci": [m for m in wszystkie if m.rodzic_id == k.id]}
            for k in wszystkie if k.rodzic_id == r.id
        ]}
        for r in wszystkie if r.poziom == "rok"
    ]
    return render(request, "planowanie/cele.html", {"drzewo": drzewo, "poziomy": mock.POZIOMY_CELOW})


def tydzien(request):
    pn = _pn(request)
    # TODO(backend): planowanie.mock.get_week_plan(pn)
    ctx = {"plan": mock.get_week_plan(pn), "pn": pn, "nd": pn + timedelta(days=6),
           "poprzedni": pn - timedelta(days=7), "nastepny": pn + timedelta(days=7), "dzis": timezone.localdate(),
           "cele_miesieczne": mock.get_goals("miesiac")}
    return renderuj(request, "planowanie/tydzien.html", "planowanie/partials/plan_tygodnia.html", ctx)


def dzis(request):
    return render(request, "planowanie/dzis.html", {"zadania": mock.get_tasks("dzis")})


def zadanie_zrobione(request, id):
    """Odhaczenie zadania (HTMX). Bez backendu: komunikat."""
    if request.method != "POST":
        raise Http404()
    # TODO(backend): oznaczenie zadania jako zrobione (complete_task(id)).
    zadanie = albo_404(next((z for z in mock.get_tasks() if z.id == id), None))
    return render(request, "planowanie/partials/zadanie_odhaczone.html", {"z": zadanie})


def inbox(request):
    return renderuj(request, "planowanie/inbox.html", "planowanie/partials/inbox_lista.html",
                    {"inbox": mock.get_inbox(), "priorytety": mock.PRIORYTETY})


def inbox_priorytet(request, id):
    """Decyzja „Priorytet?” dla pozycji inboxu (okno)."""
    pozycja = albo_404(mock.get_inbox_item(id))
    ctx = {"pozycja": pozycja, "w_dialogu": czy_htmx(request), "tytul": "Priorytet?"}
    if request.method == "POST":
        form = f.PriorytetForm(request.POST)
        return zapis_stub(request, form, partial_formularza="planowanie/partials/dialog_priorytet.html", ctx=ctx,
                          tytul="Priorytet?")
    ctx["form"] = f.PriorytetForm(initial={"id": id})
    return dialog(request, "planowanie/partials/dialog_priorytet.html", ctx, "Priorytet?")


def kiedys(request):
    return render(request, "planowanie/kiedys.html", {"zadania": mock.get_tasks("kiedys")})


def zadania(request):
    priorytet = request.GET.get("priorytet") or None
    if priorytet not in mock.PRIORYTETY:
        priorytet = None
    ctx = {"zadania": mock.get_tasks(priorytet), "priorytety": mock.PRIORYTETY, "wybrany": priorytet or ""}
    return renderuj(request, "planowanie/zadania.html", "planowanie/partials/zadania_lista.html", ctx)


def przeglad(request):
    pn = _pn(request)
    # TODO(backend): planowanie.mock.get_week_review(pn)
    p = mock.get_week_review(pn)
    form = f.PrzegladForm(request.POST if request.method == "POST" else None, niezrobione=p.niezrobione)
    if request.method == "POST":
        return zapis_stub(request, form, partial_formularza="planowanie/partials/przeglad_form.html",
                          ctx={"p": p}, tytul="Przegląd tygodnia")
    return render(request, "planowanie/przeglad.html", {"p": p, "form": form})


# ------------------------------------------------------------------ kariera

def kariera(request):
    ctx = {
        "cel": mock.get_career_goal(),
        "dokumenty": mock.get_career_documents(),
        "nowe_oferty": mock.get_offers(status="nowa"),
        "rekrutacje": mock.get_recruitments(),
        "statusy": mock.STATUSY_REKRUTACJI,
    }
    return render(request, "planowanie/kariera.html", ctx)


def cel_zawodowy(request):
    c = mock.get_career_goal()
    form = f.CelZawodowyForm(request.POST if request.method == "POST" else None, initial=vars(c))
    if request.method == "POST":
        return zapis_stub(request, form, tytul="Cel zawodowy")
    return render(request, "planowanie/cel_zawodowy.html", {"form": form, "cel": c})


def dokumenty(request):
    return render(request, "planowanie/dokumenty.html", {"dokumenty": mock.get_career_documents()})


def oferty(request):
    zrodlo = request.GET.get("zrodlo") or None
    if zrodlo not in mock.ZRODLA_OFERT:
        zrodlo = None
    # TODO(backend): planowanie.mock.get_offers(zrodlo)
    lista = mock.get_offers(zrodlo)
    ctx = {"oferty": [(o, mock.evaluate_offer(o)) for o in lista], "zrodla": mock.ZRODLA_OFERT, "wybrane": zrodlo or ""}
    return renderuj(request, "planowanie/oferty.html", "planowanie/partials/oferty_lista.html", ctx)


def oferta(request, id):
    o = albo_404(mock.get_offer(id))
    # TODO(backend): planowanie.mock.evaluate_offer(oferta)
    return render(request, "planowanie/oferta.html",
                  {"o": o, "ocena": mock.evaluate_offer(o), "cel": mock.get_career_goal(), "zrodla": mock.ZRODLA_OFERT})


def aplikuj(request, id):
    """Aplikować? tak → dopasowanie CV → aplikacja wysłana."""
    o = albo_404(mock.get_offer(id))
    form = f.DopasowanieCVForm(request.POST if request.method == "POST" else None,
                               request.FILES if request.method == "POST" else None)
    if request.method == "POST":
        return zapis_stub(request, form, ctx={"o": o}, tytul="Aplikacja")
    return render(request, "planowanie/aplikuj.html", {"o": o, "form": form, "ocena": mock.evaluate_offer(o)})


def rekrutacje(request):
    lista = mock.get_recruitments()
    kolumny = [(k, n, [r for r in lista if r.status == k]) for k, n in mock.STATUSY_REKRUTACJI.items()]
    return render(request, "planowanie/rekrutacje.html", {"kolumny": kolumny})


def rekrutacja(request, id):
    r = albo_404(mock.get_recruitment(id))
    return render(request, "planowanie/rekrutacja.html", {"r": r, "statusy": mock.STATUSY_REKRUTACJI})
