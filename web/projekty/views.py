"""Widoki projektów (kombucza). Dane wyłącznie z projekty.mock (patrz BACKEND_TODO.md)."""

from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.http import Http404
from django.shortcuts import render
from django.utils import timezone

from wspolne.utils import albo_404, dialog, fragment, renderuj, zapis_stub

from . import forms as f
from . import mock

# slug kroku → klasa formularza (None = strona informacyjna bez formularza)
FORMULARZE = {
    "sprawdzenie": None,
    "dokup": f.DokupForm,
    "mycie": f.MycieForm,
    "nastawienie": f.NastawienieForm,
    "kontrola": f.PomiarForm,
    "fermentuj-dalej": None,
    "za-kwasna": None,
    "rozlanie": f.RozlanieForm,
    "druga-fermentacja": f.DrugaFermentacjaForm,
    "lodowka": f.LodowkaForm,
    "scoby": f.ScobyForm,
    "wylej": f.WylejForm,
}
NAZWY = dict(mock.KROKI + mock.KROKI_DODATKOWE)


def index(request):
    # TODO(backend): projekty.mock.get_projects()
    return render(request, "projekty/index.html", {"projekty": mock.get_projects()})


def kombucza(request):
    # TODO(backend): projekty.mock.get_current_batch(), next_step_for_measurement(...)
    partia = mock.get_current_batch()
    decyzja = None
    if partia and partia.pomiary:
        p = partia.pomiary[-1]
        decyzja = mock.next_step_for_measurement(p.ph, p.plesn, p.zapach, p.smak)
    return render(request, "projekty/kombucza.html", {
        "partia": partia, "decyzja": decyzja, "kroki": mock.KROKI, "statusy": mock.STATUSY_PARTII,
    })


def _initial(slug, partia):
    dzis = timezone.localdate()
    if slug in ("nastawienie", "rozlanie", "lodowka", "scoby"):
        init = {"data": dzis}
        if slug == "lodowka":
            init["spozyc_do"] = dzis + timedelta(days=30)
        return init
    if slug == "kontrola":
        return {"data": dzis, "dzien": partia.dzien if partia else 7, "temp_c": Decimal("22")}
    return {}


def krok(request, slug):
    if slug not in FORMULARZE:
        raise Http404("Nieznany krok cyklu.")
    partia = mock.get_current_batch()
    form_cls = FORMULARZE[slug]
    ctx = {
        "slug": slug, "nazwa_kroku": NAZWY[slug], "kroki": mock.KROKI, "partia": partia,
        "nr_kroku": [s for s, _ in mock.KROKI].index(slug) + 1 if slug in dict(mock.KROKI) else None,
    }
    kwargs = {}
    if slug in ("sprawdzenie", "dokup"):
        # TODO(backend): projekty.mock.get_checklist() (stan z MAGAZYNU)
        ctx["lista"] = mock.get_checklist()
        ctx["brakujace"] = [p for p in ctx["lista"] if not p.jest]
        if slug == "dokup":
            kwargs["brakujace"] = [p.nazwa for p in ctx["brakujace"]]
    if form_cls is None:
        return render(request, "projekty/krok.html", ctx)
    if request.method == "POST":
        form = form_cls(request.POST, **kwargs)
        po = None
        if slug == "kontrola" and form.is_valid():
            d = form.cleaned_data
            ctx["decyzja"] = mock.next_step_for_measurement(
                d["ph"], d["wyglad"] == "plesn", d["zapach"], d.get("smak", ""))
            po = "projekty/partials/decyzja.html"
        return zapis_stub(request, form, ctx=ctx, po_zapisie=po, tytul=ctx["nazwa_kroku"])
    if slug == "dokup":
        kwargs["initial"] = {"pozycje": kwargs.get("brakujace", [])}
    else:
        kwargs["initial"] = _initial(slug, partia)
    ctx["form"] = form_cls(**kwargs)
    return render(request, "projekty/krok.html", ctx)


def podpowiedz(request):
    """Fragment: podpowiedź następnego kroku z bieżących wartości formularza pomiaru (HTMX, na żywo)."""
    try:
        ph = Decimal(request.GET.get("ph", "").replace(",", ".")) if request.GET.get("ph") else None
    except InvalidOperation:
        ph = None
    # TODO(backend): projekty.mock.next_step_for_measurement(ph, plesn, zapach, smak)
    decyzja = mock.next_step_for_measurement(
        ph, request.GET.get("wyglad") == "plesn", request.GET.get("zapach", ""), request.GET.get("smak", ""))
    return fragment(request, "projekty/partials/decyzja.html", {"decyzja": decyzja}, "Podpowiedź")


def dziennik(request):
    # TODO(backend): projekty.mock.get_batches()
    return render(request, "projekty/dziennik.html", {"partie": mock.get_batches(), "statusy": mock.STATUSY_PARTII})


def partia(request, id):
    # TODO(backend): projekty.mock.get_batch(id)
    p = albo_404(mock.get_batch(id))
    return dialog(request, "projekty/partials/partia.html", {"p": p, "statusy": mock.STATUSY_PARTII}, p.numer)
