"""Widoki modułu Elektronika. Dane wyłącznie z elektronika.mock i magazyn.mock."""

from __future__ import annotations

from django.shortcuts import render

from magazyn import mock as magazyn_mock
from wspolne.utils import albo_404, czy_htmx, dialog, renderuj, zapis_stub

from . import forms as f
from . import mock


def _post(request):
    return request.POST if request.method == "POST" else None


def index(request):
    """ELEKTRONIKA → Sprzęt / Projekty DIY / Do kupienia."""
    serwis = mock.get_service()
    ctx = {
        "liczby": {k: len(mock.get_devices(k)) for k in mock.TYPY},
        "typy": mock.TYPY,
        "serwis_najblizszy": [s for s in serwis if s.nastepny][:4],
        "urzadzenia": {u.id: u for u in mock.get_devices()},
        "diy_w_trakcie": mock.get_diy_projects("w_trakcie"),
        "wishlist_okazje": [p for p in mock.get_wishlist() if p.ponizej_celu],
    }
    return render(request, "elektronika/index.html", ctx)


def sprzet(request):
    """Sprzęt: komputery, telefon, sieć, peryferia (filtr HTMX po typie)."""
    typ = request.GET.get("typ") or None
    if typ not in mock.TYPY:
        typ = None
    ctx = {"typ": typ, "typy": mock.TYPY, "urzadzenia": mock.get_devices(typ)}
    return renderuj(request, "elektronika/sprzet.html", "elektronika/partials/sprzet_lista.html", ctx)


def karta(request, id):
    """Karta urządzenia: model, nr seryjny, specyfikacja, konfiguracja → MAGAZYN, serwis."""
    u = albo_404(mock.get_device(id))
    ctx = {
        "u": u,
        "typy": mock.TYPY,
        "serwis": mock.get_service(u.id),
        "rodzaje": mock.RODZAJE_SERWISU,
        # TODO(backend): magazyn.mock.get_item / get_item_warranty
        "przedmiot": magazyn_mock.get_item(u.przedmiot_id) if u.przedmiot_id else None,
        "gwarancja": magazyn_mock.get_item_warranty(u.przedmiot_id) if u.przedmiot_id else None,
        "statusy_gwarancji": magazyn_mock.STATUSY_GWARANCJI,
    }
    return render(request, "elektronika/karta.html", ctx)


def urzadzenie_dodaj(request):
    form = f.UrzadzenieForm(_post(request), initial={"typ": request.GET.get("typ", "komputer")})
    if request.method == "POST":
        return zapis_stub(request, form, ctx={"przycisk": "Zapisz urządzenie"})
    return render(request, "elektronika/urzadzenie_form.html", {"form": form, "tytul": "Nowe urządzenie"})


def urzadzenie_edytuj(request, id):
    u = albo_404(mock.get_device(id))
    init = {
        "nazwa": u.nazwa, "typ": u.typ, "model": u.model, "nr_seryjny": u.nr_seryjny, "data_zakupu": u.data_zakupu,
        "specyfikacja": "\n".join(f"{k}: {v}" for k, v in u.specyfikacja.items()),
        "konfiguracja": u.konfiguracja, "przedmiot": u.przedmiot_id,
    }
    form = f.UrzadzenieForm(_post(request), initial=init)
    if request.method == "POST":
        return zapis_stub(request, form, ctx={"przycisk": "Zapisz zmiany"})
    return render(request, "elektronika/urzadzenie_form.html", {"form": form, "u": u, "tytul": f"Edycja: {u.nazwa}"})


def serwis(request):
    """Serwis i konserwacja wszystkich urządzeń, od najbliższego terminu."""
    ctx = {"serwis": mock.get_service(), "urzadzenia": {u.id: u for u in mock.get_devices()},
           "rodzaje": mock.RODZAJE_SERWISU}
    return render(request, "elektronika/serwis.html", ctx)


def serwis_dodaj(request, id):
    """Nowa czynność serwisowa dla urządzenia (okno dialogowe) → RZECZY OKRESOWE."""
    u = albo_404(mock.get_device(id))
    form = f.SerwisForm(_post(request))
    ctx = {"form": form, "u": u, "przycisk": "Dodaj czynność", "w_dialogu": czy_htmx(request),
           "uwaga_zapisu": "Powtarzalne czynności trafią jako zadania do Rzeczy okresowych."}
    if request.method == "POST":
        return zapis_stub(request, form, ctx=ctx, partial_formularza="elektronika/partials/serwis_form.html")
    return dialog(request, "elektronika/partials/serwis_form.html", ctx, "Serwis i konserwacja")


def serwis_wykonano(request, id):
    """Oznacz czynność jako wykonaną (okno dialogowe)."""
    s = albo_404(mock.get_service_item(id))
    form = f.WykonanoForm(_post(request))
    ctx = {"form": form, "s": s, "u": mock.get_device(s.urzadzenie_id), "przycisk": "Zapisz wykonanie",
           "w_dialogu": czy_htmx(request)}
    if request.method == "POST":
        return zapis_stub(request, form, ctx=ctx, partial_formularza="elektronika/partials/wykonano_form.html")
    return dialog(request, "elektronika/partials/wykonano_form.html", ctx, "Wykonano")


def diy(request):
    status = request.GET.get("status") or None
    if status not in mock.STATUSY_DIY:
        status = None
    ctx = {"projekty": mock.get_diy_projects(status), "statusy": mock.STATUSY_DIY, "status": status}
    return renderuj(request, "elektronika/diy.html", "elektronika/partials/diy_lista.html", ctx)


def diy_dodaj(request):
    form = f.ProjektDIYForm(_post(request))
    if request.method == "POST":
        return zapis_stub(request, form, ctx={"przycisk": "Zapisz projekt"})
    return render(request, "elektronika/diy_dodaj.html", {"form": form})


def do_kupienia(request):
    """Do kupienia: wishlist, porównanie cen → FINANSE."""
    return render(request, "elektronika/do_kupienia.html",
                  {"pozycje": mock.get_wishlist(), "priorytety": mock.PRIORYTETY})


def wishlist_dodaj(request):
    form = f.WishlistForm(_post(request))
    if request.method == "POST":
        return zapis_stub(request, form, ctx={"przycisk": "Dodaj do listy"})
    return render(request, "elektronika/wishlist_dodaj.html", {"form": form})
