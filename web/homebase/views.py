"""Widoki HomeBase. Kontakty i miejsca: wspolne.services (baza). Reszta: homebase.mock (patrz BACKEND_TODO.md)."""

from django.conf import settings
from django.forms import model_to_dict
from django.shortcuts import get_object_or_404, render
from django.urls import reverse

from wspolne import services
from wspolne.models import Kontakt, Lokalizacja
from wspolne.utils import (buduj_drzewo, czy_htmx, dialog, formularz_w_dialogu, renderuj, tylko_z_baza,
                           usuwanie_w_dialogu, zapis_stub)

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
    """Wszystkie kontakty (wspolne), z filtrem po roli."""
    rola = request.GET.get("rola", "")
    if rola not in Kontakt.ROLE:
        rola = ""
    return render(request, "homebase/kontakty.html", {
        "kontakty": services.get_contacts(rola or None), "role": Kontakt.ROLE, "rola": rola, "z_baza": settings.NF_BAZA})


def kontakty_dodaj(request):
    form = f.KontaktForm(request.POST if request.method == "POST" else None)

    def zapisz(d):
        return f"Dodano kontakt: {Kontakt.objects.create(**d)}."

    return formularz_w_dialogu(request, form, "Nowy kontakt", zapisz=zapisz, cel=reverse("homebase:kontakty"))


def kontakty_edytuj(request, id):
    tylko_z_baza()
    k = get_object_or_404(Kontakt, pk=id)
    form = f.KontaktForm(request.POST if request.method == "POST" else None,
                         initial=model_to_dict(k, exclude=["id"]))

    def zapisz(d):
        Kontakt.objects.filter(pk=k.pk).update(**d)
        return f"Zapisano kontakt: {d['imie']} {d['nazwisko']}".strip() + "."

    return formularz_w_dialogu(request, form, f"Kontakt: {k}", zapisz=zapisz, cel=reverse("homebase:kontakty"))


def kontakty_usun(request, id):
    tylko_z_baza()
    k = get_object_or_404(Kontakt, pk=id)
    return usuwanie_w_dialogu(request, k, f"Usunąć kontakt {k}?", "Telefon i e-mail tej osoby znikną z bazy.",
                              cel=reverse("homebase:kontakty"))


def pokoje(request):
    return renderuj(request, "homebase/pokoje.html", "wspolne/partials/drzewo_lokalizacji.html",
                    {"drzewo": buduj_drzewo(services.get_locations()), "poziomy": Lokalizacja.POZIOMY,
                     "edycja": settings.NF_BAZA})


def pokoje_dodaj(request):
    """Nowe miejsce. ?w=<id> podpowiada, w czym leży, i o poziom mniejszy rozmiar."""
    w_czym = request.GET.get("w", "")
    rodzic = services.get_location(int(w_czym)) if w_czym.isdecimal() else None
    poziomy = list(Lokalizacja.POZIOMY)
    initial = {"poziom": "dom"}
    if rodzic and rodzic.poziom != "polka":
        initial = {"rodzic": rodzic.id, "poziom": poziomy[poziomy.index(rodzic.poziom) + 1]}
    form = f.PokojForm(request.POST if request.method == "POST" else None, initial=initial)

    def zapisz(d):
        return f"Dodano miejsce: {Lokalizacja.objects.create(rodzic_id=d.pop('rodzic'), **d)}."

    return formularz_w_dialogu(request, form, "Nowe miejsce", zapisz=zapisz, cel=reverse("homebase:pokoje"))


def pokoje_edytuj(request, id):
    tylko_z_baza()
    m = get_object_or_404(Lokalizacja, pk=id)
    form = f.PokojForm(request.POST if request.method == "POST" else None, miejsce=m,
                       initial=model_to_dict(m, exclude=["id"]))

    def zapisz(d):
        Lokalizacja.objects.filter(pk=m.pk).update(**d)
        return f"Zapisano miejsce: {d['nazwa']}."

    return formularz_w_dialogu(request, form, f"Miejsce: {m}", zapisz=zapisz, cel=reverse("homebase:pokoje"))


def pokoje_usun(request, id):
    tylko_z_baza()
    m = get_object_or_404(Lokalizacja, pk=id)
    blokada = ("W środku są inne miejsca. Najpierw je usuń albo przenieś." if m.dzieci.exists() else "")
    return usuwanie_w_dialogu(request, m, f"Usunąć miejsce {m}?", "Zniknie z listy pokoi i schowków.",
                              cel=reverse("homebase:pokoje"), blokada=blokada)
