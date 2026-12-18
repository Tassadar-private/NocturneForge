"""Widoki wycieczek. Dane wyłącznie z wycieczki.mock (patrz BACKEND_TODO.md)."""

from django.http import Http404
from django.shortcuts import render
from django.utils import timezone

from wspolne.utils import albo_404, dialog, fragment, renderuj, zapis_stub

from . import forms as f
from . import mock


def _post(request):
    return request.POST if request.method == "POST" else None


def _wyjazd(id):
    # TODO(backend): wycieczki.mock.get_trip(id)
    return albo_404(mock.get_trip(id))


def _ctx_wyjazdu(w, krok):
    return {"w": w, "krok": krok, "statusy": mock.STATUSY_WYJAZDU}


def index(request):
    # TODO(backend): wycieczki.mock.get_trips()
    wyjazdy = mock.get_trips()
    grupy = [(k, n, [w for w in wyjazdy if w.status == k]) for k, n in mock.STATUSY_WYJAZDU.items()]
    return render(request, "wycieczki/index.html", {"grupy": grupy, "statusy": mock.STATUSY_WYJAZDU})


def pomysl(request):
    form = f.PomyslForm(_post(request))
    if request.method == "POST":
        return zapis_stub(request, form, tytul="Pomysł")
    return render(request, "wycieczki/pomysl.html", {"form": form})


def wyjazd(request, id):
    w = _wyjazd(id)
    ctx = _ctx_wyjazdu(w, "przeglad")
    # TODO(backend): get_day_plan(id), get_packing_list(id), get_trip_costs(id)
    ctx.update(plan=mock.get_day_plan(id), pakowanie=mock.get_packing_list(id), koszty=mock.get_trip_costs(id))
    ctx["spakowane"] = sum(1 for p in ctx["pakowanie"] if p.spakowane)
    return render(request, "wycieczki/wyjazd.html", ctx)


def planowanie(request, id):
    w = _wyjazd(id)
    form = f.PlanowanieForm(_post(request), initial={"od": w.od, "do": w.do, "budzet": w.budzet,
                                                     "transport": w.transport, "nocleg": w.nocleg})
    if request.method == "POST":
        return zapis_stub(request, form, tytul="Planowanie")
    return render(request, "wycieczki/planowanie.html", {**_ctx_wyjazdu(w, "planowanie"), "form": form})


def plan_dnia(request, id):
    w = _wyjazd(id)
    form = f.PunktPlanuForm(_post(request), wyjazd=w, initial={"dzien": w.od})
    if request.method == "POST":
        return zapis_stub(request, form, tytul="Plan dnia")
    plan = mock.get_day_plan(id)
    miejsca = {m.id: m for m in mock.get_places()}
    dni = []
    for p in plan:
        if not dni or dni[-1][0] != p.dzien:
            dni.append((p.dzien, []))
        dni[-1][1].append((p, miejsca.get(p.miejsce_id)))
    return render(request, "wycieczki/plan_dnia.html", {**_ctx_wyjazdu(w, "plan_dnia"), "dni": dni, "form": form})


def pakowanie(request, id):
    w = _wyjazd(id)
    pozycje = mock.get_packing_list(id)
    form = f.PakowanieForm(_post(request), pozycje=pozycje,
                           initial={"spakowane": [p.nazwa for p in pozycje if p.spakowane]})
    if request.method == "POST":
        return zapis_stub(request, form, tytul="Pakowanie")
    return render(request, "wycieczki/pakowanie.html",
                  {**_ctx_wyjazdu(w, "pakowanie"), "pozycje": pozycje, "form": form})


def po_wyjezdzie(request, id):
    w = _wyjazd(id)
    form = f.PoWyjezdzieForm(_post(request), request.FILES if request.method == "POST" else None,
                             initial={"notatki": w.notatki})
    if request.method == "POST":
        return zapis_stub(request, form, tytul="Po wyjeździe")
    return render(request, "wycieczki/po_wyjezdzie.html", {**_ctx_wyjazdu(w, "po_wyjezdzie"), "form": form})


def rozliczenie(request, id):
    w = _wyjazd(id)
    koszty = mock.get_trip_costs(id)
    form = f.RozliczenieForm(_post(request), koszty=koszty)
    if request.method == "POST":
        return zapis_stub(request, form, tytul="Rozliczenie")
    suma_plan = sum(k.plan for k in koszty)
    suma_fakt = sum(k.faktycznie for k in koszty if k.faktycznie is not None)
    return render(request, "wycieczki/rozliczenie.html", {
        **_ctx_wyjazdu(w, "rozliczenie"), "koszty": koszty, "form": form, "suma_plan": suma_plan,
        "suma_fakt": suma_fakt, "rozliczone": all(k.faktycznie is not None for k in koszty),
    })


# ----------------------------------------------------------------- oceny

def ocena_wybor(request):
    """Ocena na bieżąco → Restauracja czy miejsce?"""
    return render(request, "wycieczki/ocena_wybor.html", {"typy": mock.TYPY_MIEJSC})


def ocena(request, typ):
    if typ not in mock.TYPY_MIEJSC:
        raise Http404("Nieznany rodzaj miejsca.")
    initial = {"data": timezone.localdate()}
    if request.GET.get("miejsce", "").isdigit():
        initial["miejsce"] = int(request.GET["miejsce"])
    form = f.OcenaForm(_post(request), request.FILES if request.method == "POST" else None, typ=typ, initial=initial)
    if request.method == "POST":
        # TODO(backend): zapis OCENA jako nowy wiersz (bez nadpisywania poprzednich wizyt).
        return zapis_stub(request, form, tytul="Karta oceny")
    return render(request, "wycieczki/ocena.html", {"form": form, "typ": typ, "nazwa_typu": mock.TYPY_MIEJSC[typ],
                                                    "skala": mock.get_rating_scale()})


def skala(request):
    # TODO(backend): wycieczki.mock.get_rating_scale()
    return dialog(request, "wycieczki/partials/skala.html", {"skala": mock.get_rating_scale()}, "Skala ocen")


def baza(request):
    form = f.FiltrBazyForm(request.GET or None)
    wyniki = []
    if form.is_bound:
        if form.is_valid():
            d = form.cleaned_data
            wyniki = mock.search_rated_places(d.get("miasto", ""), d.get("min_ocena"), d.get("wrocilbym", ""),
                                              d.get("ocena_od"), d.get("typ", ""))
    else:
        # TODO(backend): wycieczki.mock.search_rated_places(miasto, min_ocena, wrocilbym, ocena_od, typ)
        wyniki = mock.search_rated_places()
    ctx = {"form": form, "wyniki": wyniki, "statusy": mock.STATUSY_MIEJSCA, "wrocilbym": mock.WROCILBYM,
           "typy": mock.TYPY_MIEJSC}
    return renderuj(request, "wycieczki/baza.html", "wycieczki/partials/baza_wyniki.html", ctx)


def miejsce(request, id):
    # TODO(backend): wycieczki.mock.get_place(id), get_ratings(id)
    m = albo_404(mock.get_place(id))
    oceny = mock.get_ratings(id)
    ostatnia = oceny[0] if oceny else None
    stara = bool(ostatnia and (timezone.localdate() - ostatnia.data).days > mock.LATA_DO_SPRAWDZENIA * 365)
    ctx = {"m": m, "oceny": oceny, "ostatnia": ostatnia, "stara": stara, "statusy": mock.STATUSY_MIEJSCA,
           "wrocilbym": mock.WROCILBYM, "typy": mock.TYPY_MIEJSC, "dziala": request.GET.get("dziala", ""),
           "kryteria": dict(mock.get_criteria(m.typ)), "skala": mock.get_rating_scale()}
    return renderuj(request, "wycieczki/miejsce.html", "wycieczki/partials/decyzja_miejsca.html", ctx)


def zamknij(request, id):
    m = albo_404(mock.get_place(id))
    form = f.ZamknijForm(_post(request))
    ctx = {"m": m, "form": form}
    if request.method == "POST":
        return zapis_stub(request, form, ctx=ctx,
                          tytul="Oznacz jako zamknięte")
    return dialog(request, "wycieczki/partials/zamknij.html", ctx, "Oznacz jako zamknięte")


def uzyj(request, id):
    m = albo_404(mock.get_place(id))
    oceny = mock.get_ratings(id)
    stara = bool(oceny and (timezone.localdate() - oceny[0].data).days > mock.LATA_DO_SPRAWDZENIA * 365)
    plan = next((w for w in mock.get_trips() if w.status == "planowany"), None)
    form = f.UzyjWPlanieForm(_post(request), wymagaj_sprawdzenia=stara,
                             initial={"wyjazd": plan.id if plan else None, "dzien": plan.od if plan else None})
    if request.method == "POST":
        return zapis_stub(request, form, tytul="Użyj w planie")
    return render(request, "wycieczki/uzyj.html", {"m": m, "form": form, "stara": stara})


def kalibracja(request):
    form = f.KalibracjaForm(_post(request))
    if request.method == "POST":
        return zapis_stub(request, form, tytul="Kalibracja")
    # TODO(backend): wycieczki.mock.get_calibration()
    return render(request, "wycieczki/kalibracja.html", {"wzorce": mock.get_calibration(), "form": form,
                                                         "skala": mock.get_rating_scale()})
