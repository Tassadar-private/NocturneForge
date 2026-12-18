import re
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.http import Http404, HttpResponse, HttpResponseBadRequest, HttpResponseRedirect
from django.shortcuts import render
from django.urls import get_resolver, reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from . import dostep, konto, mock, postep
from .forms import LogowanieForm, OsobaForm, PodgladRoliForm, PrzyznaniaForm
from .nav import MODULY, MODULY_PO_APP
from .utils import KOMUNIKAT_ZAPISU, zapis_stub, albo_404, buduj_drzewo, czy_htmx, dialog, fragment, renderuj


def start(request):
    """Start zależny od roli: anonim — wizytówka (bez modułów i przypomnień),
    gość — heksy dostępnych modułów (bez przypomnień), właściciel — wszystko."""
    r = dostep.rola(request)
    if r == dostep.ANONIM:
        return render(request, "wspolne/start_anonim.html")
    dostepne = dostep.moduly_dostepne(request)
    ctx = {
        "moduly": [m for m in MODULY if m.app in dostepne],
        "moduly_po_app": MODULY_PO_APP,
        # Przypomnienia są prywatne (leki, finanse): tylko właściciel.
        # TODO(backend): wspolne.mock.get_upcoming_reminders(limit=12)
        "przypomnienia": mock.get_upcoming_reminders(limit=12) if r == dostep.WLASCICIEL else None,
    }
    return render(request, "wspolne/start.html", ctx)


def agenci(request):
    status = request.GET.get("status", "")
    agenci_lista = mock.get_agents()
    if status in mock.STATUSY_AGENTOW:
        agenci_lista = [a for a in agenci_lista if a.status == status]
    ctx = {
        "agenci": agenci_lista,
        "statusy": mock.STATUSY_AGENTOW,
        "wybrany_status": status,
        "liczniki": {
            s: sum(1 for a in mock.get_agents() if a.status == s) for s in mock.STATUSY_AGENTOW
        },
        "rejestr": mock.get_hash_registry(),
    }
    return renderuj(request, "wspolne/agenci.html", "wspolne/partials/agenci_lista.html", ctx)


def agenci_lista(request):
    """Fragment listy agentów do szuflady „Stan agentów” (ładowany przez HTMX przy pierwszym otwarciu)."""
    # TODO(backend): wspolne.mock.get_agents()
    return fragment(
        request,
        "wspolne/partials/agenci_lista.html",
        {"agenci": mock.get_agents(), "statusy": mock.STATUSY_AGENTOW},
        "Stan agentów",
    )


def agent(request, slug):
    a = albo_404(mock.get_agent(slug))
    return dialog(request, "wspolne/partials/agent_dialog.html", {"agent": a, "statusy": mock.STATUSY_AGENTOW}, a.nazwa)


def lokalizacje(request):
    """Drzewo lokalizacji: wspólny fragment używany przez magazyn i homebase."""
    lok = mock.get_locations()
    return renderuj(
        request,
        "wspolne/lokalizacje.html",
        "wspolne/partials/drzewo_lokalizacji.html",
        {"drzewo": buduj_drzewo(lok)},
    )


def _bezpieczny_cel(request, cel: str) -> str:
    if cel and url_has_allowed_host_and_scheme(cel, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return cel
    return "/"


def _po_zmianie_konta(request, cel: str):
    """Przekierowanie po zalogowaniu / wylogowaniu (HTMX: HX-Redirect) bez ciasteczek podglądu."""
    if czy_htmx(request):
        odp = HttpResponse(status=200)
        odp["HX-Redirect"] = cel
    else:
        odp = HttpResponseRedirect(cel)
    odp.delete_cookie(dostep.COOKIE_ROLA)
    odp.delete_cookie(dostep.COOKIE_OSOBA)
    return odp


def logowanie(request):
    """Panel logowania (szuflada w base.html; bez JS — pełna strona).

    Sprawdza lokalne konto (wspolne/konto.py); po sukcesie rola trafia do podpisanej sesji.
    Hasło nigdy nie wraca w odpowiedzi. TODO(backend): authenticate() + login(), limit prób (django-axes).
    """
    form = LogowanieForm(request.POST if request.method == "POST" else None,
                         initial={"next": request.GET.get("next", "")})
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        dane = konto.uwierzytelnij(d["login"], d["haslo"])
        if dane:
            konto.zaloguj(request, dane, d["zapamietaj"])
            return _po_zmianie_konta(request, _bezpieczny_cel(request, d.get("next") or ""))
        form.add_error(None, "Nieprawidłowy login lub hasło.")
    ctx = {"form": form}
    partial = "wspolne/partials/logowanie_form.html"
    if czy_htmx(request):
        return render(request, partial, ctx)
    return render(request, "wspolne/logowanie.html", {**ctx, "partial": partial})


@require_POST
def wylogowanie(request):
    konto.wyloguj(request)
    return _po_zmianie_konta(request, "/")


def robots(request):
    """robots.txt: cała strona wyłączona z indeksowania."""
    return HttpResponse("User-agent: *\nDisallow: /\n", content_type="text/plain; charset=utf-8")


@require_POST
def podglad_roli(request):
    """Przełącznik podglądu roli (makieta). Działa tylko przy settings.NF_PODGLAD_ROLI;
    ustawia ciasteczka nf_rola / nf_osoba i wraca na poprzednią stronę.
    TODO(backend): usunąć po podłączeniu prawdziwych kont (rola z request.user)."""
    if not getattr(settings, "NF_PODGLAD_ROLI", False):
        raise Http404
    form = PodgladRoliForm(request.POST, osoby=mock.get_osoby_z_dostepem())
    if not form.is_valid():
        return HttpResponseBadRequest("Nieprawidłowy wybór podglądu.")
    wybor = form.cleaned_data["widok"]
    rola, _, osoba_id = wybor.partition(":")
    cel = form.cleaned_data.get("next") or "/"
    if not url_has_allowed_host_and_scheme(cel, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        cel = "/"
    odp = HttpResponseRedirect(cel)
    odp.set_cookie(dostep.COOKIE_ROLA, rola, httponly=True, samesite="Lax")
    if osoba_id:
        odp.set_cookie(dostep.COOKIE_OSOBA, osoba_id, httponly=True, samesite="Lax")
    else:
        odp.delete_cookie(dostep.COOKIE_OSOBA)
    return odp


def dostepy(request):
    """Ekran „Dostępy” (tylko właściciel): osoby, grupy, ważność i przyznane moduły."""
    _M = MODULY_PO_APP
    osoby = []
    for o in mock.get_osoby_z_dostepem():  # TODO(backend): wspolne.mock.get_osoby_z_dostepem()
        form = PrzyznaniaForm(
            initial={"moduly": sorted(o.moduly_dodatkowe & dostep.DO_PRZYZNANIA),
                     "wazne_do": o.wazne_do},
            auto_id=f"os{o.id}-%s",
        )
        osoby.append({"osoba": o, "form": form, "dziala": sorted(_M[a].nazwa for a in dostep.przyznane(o))})
    ctx = {
        "osoby": osoby,
        "zawsze": [_M[a].nazwa for a in sorted(dostep.GOSC_ZAWSZE) if a in _M],
        "do_przyznania": [_M[a].nazwa for a in sorted(dostep.DO_PRZYZNANIA) if a in _M],
    }
    return render(request, "wspolne/dostepy.html", ctx)


@require_POST
def dostepy_zapisz(request, id):
    """Zapis przyznań osoby (moduły z DO_PRZYZNANIA + data ważności)."""
    o = albo_404(mock.get_osoba(id))
    form = PrzyznaniaForm(request.POST, auto_id=f"os{o.id}-%s")
    # TODO(backend): zapisać przyznania osoby (moduły ∩ DO_PRZYZNANIA, wazne_do).
    return zapis_stub(request, form, ctx={"osoba": o, "wroc_url": reverse("wspolne:dostepy")},
                      partial_formularza="wspolne/partials/przyznania_form.html", tytul=f"Dostęp: {o.nazwa}")


def dostepy_dodaj(request):
    """Dialog: nowa osoba z dostępem."""
    form = OsobaForm(request.POST if request.method == "POST" else None)
    tytul = "Nowa osoba z dostępem"
    if request.method == "POST":
        # TODO(backend): utworzyć osobę (zaproszenie, grupa, przyznania).
        return zapis_stub(request, form, ctx={"w_dialogu": czy_htmx(request), "wroc_url": reverse("wspolne:dostepy")}, tytul=tytul)
    return dialog(request, "wspolne/partials/form_dialog.html", {"form": form, "tytul": tytul}, tytul)


def dostepy_usun(request, id):
    """Dialog: usunięcie osoby (potwierdzenie, POST zwraca komunikat zapisu)."""
    o = albo_404(mock.get_osoba(id))
    if request.method == "POST":
        # TODO(backend): usunąć osobę i jej przyznania.
        return fragment(request, "wspolne/partials/zapis_wynik.html",
                        {"komunikat": KOMUNIKAT_ZAPISU, "w_dialogu": czy_htmx(request),
                         "wroc_url": reverse("wspolne:dostepy")}, "Usuń osobę")
    return dialog(request, "wspolne/partials/dostepy_usun.html", {"osoba": o, "tytul": f"Usunąć {o.nazwa}?"}, "Usuń osobę")


# ------------------------------------------------------------------ o projekcie (dla rekrutera, publiczne)

@lru_cache(maxsize=1)
def _liczby_projektu() -> dict:
    """Liczby liczone z kodu, żeby opis się nie zdezaktualizował. Bez danych z mock.py."""
    nazwy = set()

    def zbierz(wzorce, prefiks=""):
        for w in wzorce:
            if hasattr(w, "url_patterns"):
                zbierz(w.url_patterns, prefiks + (f"{w.namespace}:" if w.namespace else ""))
            elif w.name:
                nazwy.add(prefiks + w.name)

    zbierz(get_resolver().url_patterns)
    katalog_testow = Path(settings.BASE_DIR).parent / "tests"
    testy = sum(len(re.findall(r"^\s+def test_", p.read_text(encoding="utf-8"), re.M))
                for p in katalog_testow.rglob("test_*.py")) if katalog_testow.is_dir() else None
    szablony = sum(1 for _ in (Path(settings.BASE_DIR) / "templates").rglob("*.html"))
    return {"moduly": len(MODULY), "adresy": len([n for n in nazwy if not n.startswith("admin:")]),
            "testy": testy, "szablony": szablony}


def o_projekcie(request):
    """Techniczny opis aplikacji dla rekrutera. Dostępny dla każdego (także bez logowania).
    Nie pokazuje żadnych danych użytkownika — tylko architekturę, stos i zasady."""
    return render(request, "wspolne/o_projekcie.html", {"liczby": _liczby_projektu(), "moduly": MODULY})


# ------------------------------------------------------------------ plan budowy (tylko właściciel)

def _plan_ctx(zrobione=None) -> dict:
    return {**postep.plan(zrobione), "moduly_liczba": len(MODULY)}


def plan_budowy(request):
    """Plan budowy z odhaczaniem. HTMX (szuflada) dostaje sam formularz, bez HTMX — pełna strona."""
    ctx = _plan_ctx()
    if czy_htmx(request):
        return render(request, "wspolne/partials/plan_budowy.html", ctx)
    return render(request, "wspolne/plan_budowy.html", ctx)


@require_POST
def plan_budowy_zapisz(request):
    """Zapisuje zbiór odhaczonych kroków (nieznane id są pomijane)."""
    zrobione = set(request.POST.getlist("zrobione")) & postep.wszystkie_id()
    postep.zapisz(zrobione)
    if czy_htmx(request):
        return render(request, "wspolne/partials/plan_zapisano.html", _plan_ctx(zrobione))
    return HttpResponseRedirect(reverse("wspolne:plan_budowy"))
