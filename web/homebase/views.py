"""Widoki HomeBase. Dane wyłącznie z homebase.mock (patrz BACKEND_TODO.md)."""

from django.shortcuts import render

from wspolne.utils import buduj_drzewo, czy_htmx, dialog, renderuj, zapis_stub

from . import forms as f
from . import mock

FORM_DIALOG = "homebase/partials/form_dialog.html"


def _formularz_w_dialogu(request, form_cls, tytul, initial=None):
    """GET: okno z formularzem. POST: zapis-atrapa (podmienia sam <form>)."""
    form = form_cls(request.POST if request.method == "POST" else None, initial=initial)
    if request.method == "POST":
        return zapis_stub(request, form, ctx={"w_dialogu": czy_htmx(request)}, tytul=tytul)
    return dialog(request, FORM_DIALOG, {"form": form, "tytul": tytul}, tytul)


def index(request):
    """Dashboard: dziś w domu."""
    ctx = {
        # TODO(backend): homebase.mock.get_today_dashboard(), get_base_location()
        "pozycje": mock.get_today_dashboard(),
        "baza": mock.get_base_location(),
    }
    return render(request, "homebase/index.html", ctx)


def lokalizacja(request):
    baza = mock.get_base_location()
    form = f.LokalizacjaBazowaForm(
        request.POST if request.method == "POST" else None,
        initial={"adres": baza.adres, "strefa_czasowa": baza.strefa_czasowa,
                 "domyslne_miejsce_wydarzen": baza.domyslne_miejsce_wydarzen},
    )
    if request.method == "POST":
        return zapis_stub(request, form, tytul="Lokalizacja bazowa")
    return render(request, "homebase/lokalizacja.html", {"form": form, "baza": baza})


def miejsca(request):
    # TODO(backend): homebase.mock.get_other_places()
    return render(request, "homebase/miejsca.html", {"miejsca": mock.get_other_places()})


def miejsca_dodaj(request):
    return _formularz_w_dialogu(request, f.MiejscePobytuForm, "Nowe miejsce pobytu")


def obowiazki(request):
    # TODO(backend): homebase.mock.get_chores()
    lista = sorted(mock.get_chores(), key=lambda o: o.nastepny)
    return render(request, "homebase/obowiazki.html", {"obowiazki": lista})


def obowiazki_dodaj(request):
    return _formularz_w_dialogu(request, f.ObowiazekForm, "Nowy obowiązek")


def obowiazki_wykonane(request, id):
    from django.utils import timezone

    return _formularz_w_dialogu(request, f.WykonanoForm, "Oznacz jako zrobione",
                                initial={"obowiazek_id": id, "data": timezone.localdate()})


def siec(request):
    # TODO(backend): homebase.mock.get_network_devices()
    return render(request, "homebase/siec.html", {"urzadzenia": mock.get_network_devices()})


def smart(request):
    status = request.GET.get("status", "")
    # TODO(backend): homebase.mock.get_smart_devices()
    lista = [u for u in mock.get_smart_devices() if not status or u.status == status]
    return renderuj(request, "homebase/smart.html", "homebase/partials/smart_lista.html",
                    {"urzadzenia": lista, "status": status})


def kontakty(request):
    # TODO(backend): homebase.mock.get_service_contacts()
    return render(request, "homebase/kontakty.html", {"kontakty": mock.get_service_contacts()})


def kontakty_dodaj(request):
    return _formularz_w_dialogu(request, f.KontaktForm, "Nowy kontakt")


def pokoje(request):
    # TODO(backend): homebase.mock.get_locations()
    return renderuj(request, "homebase/pokoje.html", "wspolne/partials/drzewo_lokalizacji.html",
                    {"drzewo": buduj_drzewo(mock.get_locations())})


def pokoje_dodaj(request):
    return _formularz_w_dialogu(request, f.PokojForm, "Nowe miejsce przechowywania")
