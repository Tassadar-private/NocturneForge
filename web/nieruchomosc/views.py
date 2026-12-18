"""Widoki modułu nieruchomosc. Dane wyłącznie z nieruchomosc.mock (patrz BACKEND_TODO.md)."""

from decimal import Decimal

from django.shortcuts import render
from django.utils import timezone

from wspolne.utils import albo_404, czy_htmx, dialog, fragment, renderuj, zapis_stub

from . import forms as f
from . import mock

FORM_DIALOG = "nieruchomosc/partials/form_dialog.html"
STATUSY_OFERT = {"nowa": "nowa", "analiza": "analiza", "ogledziny": "oględziny", "odrzucone": "odrzucone", "kupione": "kupione"}
STATUSY_USTERKI = dict(f.STATUSY_USTERKI)


def _formularz_w_dialogu(request, form_cls, tytul, initial=None, form_kwargs=None, ctx=None):
    """GET: okno z formularzem. POST: zapis-atrapa (podmienia sam <form>)."""
    form = form_cls(request.POST if request.method == "POST" else None,
                    request.FILES if request.method == "POST" else None,
                    initial=initial, **(form_kwargs or {}))
    ctx = {**(ctx or {}), "tytul": tytul}
    if request.method == "POST":
        return zapis_stub(request, form, ctx={**ctx, "w_dialogu": czy_htmx(request)}, tytul=tytul)
    return dialog(request, FORM_DIALOG, {**ctx, "form": form}, tytul)


def _strona_formularza(request, form_cls, szablon, ctx, initial=None, tytul=""):
    """Pełna strona z formularzem; POST → zapis-atrapa."""
    form = form_cls(request.POST if request.method == "POST" else None,
                    request.FILES if request.method == "POST" else None, initial=initial)
    if request.method == "POST":
        return zapis_stub(request, form, ctx=ctx, tytul=tytul)
    return render(request, szablon, {**ctx, "form": form})


# ------------------------------------------------------------------ start

def index(request):
    # TODO(backend): nieruchomosc.mock.get_summary()
    return render(request, "nieruchomosc/index.html", {"podsumowanie": mock.get_summary()})


# ------------------------------------------------------------------ obecne mieszkanie

def obecne(request):
    m = mock.get_current_flat()
    koszty = mock.get_fixed_costs()
    ctx = {
        "m": m,
        "koszty": koszty,
        "koszty_suma": sum((k.kwota for k in koszty), Decimal(0)),
        "dokumenty": mock.get_documents(),
        "usterki": mock.get_faults(m.id),
        "wyposazenie": mock.get_equipment(),
        "terminy": mock.get_deadlines(),
        "dzis": timezone.localdate(),
        "statusy_usterki": STATUSY_USTERKI,
    }
    return render(request, "nieruchomosc/obecne.html", ctx)


def usterki(request):
    mieszkanie = request.GET.get("mieszkanie", "")
    status = request.GET.get("status", "")
    lista = mock.get_faults(int(mieszkanie) if mieszkanie.isdigit() else None)
    if status in STATUSY_USTERKI:
        lista = [u for u in lista if u.status == status]
    ctx = {
        "usterki": lista,
        "mieszkania": {m.id: m for m in [mock.get_current_flat(), *mock.get_my_flats()]},
        "statusy_usterki": STATUSY_USTERKI,
        "wybrane_mieszkanie": mieszkanie,
        "wybrany_status": status,
    }
    return renderuj(request, "nieruchomosc/usterki.html", "nieruchomosc/partials/usterki_lista.html", ctx)


def usterki_dodaj(request):
    mieszkania = [mock.get_current_flat(), *mock.get_my_flats()]
    return _formularz_w_dialogu(request, f.UsterkaForm, "Zgłoszenie usterki",
                                initial={"data": timezone.localdate()}, form_kwargs={"mieszkania": mieszkania})


def usterka(request, id):
    u = albo_404(mock.get_fault(id))
    form = f.StatusUsterkiForm(request.POST if request.method == "POST" else None,
                               initial={"status": u.status, "kto_naprawia": u.kto_naprawia, "koszt": u.koszt})
    ctx = {"u": u, "m": mock.get_flat(u.mieszkanie_id), "statusy_usterki": STATUSY_USTERKI, "form": form,
           "tytul": "Usterka"}
    if request.method == "POST":
        return zapis_stub(request, form, ctx={**ctx, "w_dialogu": czy_htmx(request)}, tytul="Usterka")
    return dialog(request, "nieruchomosc/partials/usterka.html", ctx, "Usterka")


# ------------------------------------------------------------------ wynajem

def wynajem(request):
    mieszkania = mock.get_my_flats()
    wiersze = []
    for m in mieszkania:
        najem = mock.get_rental(m.id)
        wiersze.append({
            "m": m, "najem": najem,
            "najemca": mock.get_tenant(najem) if najem else None,
            "zalegle": len(mock.get_payments(najem.id, "zalegle")) if najem else 0,
        })
    return render(request, "nieruchomosc/wynajem.html", {"wiersze": wiersze})


def mieszkanie(request, id):
    m = albo_404(mock.get_flat(id))
    najem = mock.get_rental(m.id)
    ctx = {
        "m": m,
        "najem": najem,
        "najemca": mock.get_tenant(najem) if najem else None,
        "wplaty": mock.get_payments(najem.id) if najem else [],
        "usterki": mock.get_faults(m.id),
        "ogloszenie": mock.get_listing(m.id),
        "statusy_usterki": STATUSY_USTERKI,
        "status_wplat": "",
        "dni_do_konca": (najem.do - timezone.localdate()).days if najem else None,
    }
    return render(request, "nieruchomosc/mieszkanie.html", ctx)


def wplaty(request, id):
    """Fragment: wpłaty najmu z filtrem statusu."""
    m = albo_404(mock.get_flat(id))
    najem = albo_404(mock.get_rental(m.id))
    status = request.GET.get("status", "")
    ctx = {"m": m, "najem": najem, "status_wplat": status,
           "wplaty": mock.get_payments(najem.id, status if status in ("zaplacone", "zalegle") else None)}
    return renderuj(request, "nieruchomosc/wplaty.html", "nieruchomosc/partials/wplaty.html", ctx)


def najem_form(request, id):
    m = albo_404(mock.get_flat(id))
    najem = mock.get_rental(m.id)
    initial = {}
    if najem:
        initial = {"najemca": najem.najemca_id, "czynsz": najem.czynsz, "dzien_platnosci": najem.dzien_platnosci,
                   "kaucja": najem.kaucja, "od": najem.od, "do": najem.do}
    return _strona_formularza(request, f.NajemForm, "nieruchomosc/najem_form.html", {"m": m, "najem": najem},
                              initial=initial, tytul="Najem")


def ogloszenie(request, id):
    m = albo_404(mock.get_flat(id))
    return _formularz_w_dialogu(request, f.OgloszenieForm, f"Ogłoszenie: {m.nazwa}")


def przypomnij(request, id):
    w = albo_404(mock.get_payment(id))
    tresc = f"Dzień dobry, przypominam o płatności czynszu za {w.za_miesiac:%m.%Y} ({w.kwota} zł). Pozdrawiam."
    return _formularz_w_dialogu(request, f.PrzypomnienieNajemcyForm, "Przypomnienie najemcy",
                                initial={"tresc": tresc}, ctx={"w": w})


# ------------------------------------------------------------------ zakup kolejnych

def oferty(request):
    status = request.GET.get("status", "")
    # TODO(backend): nieruchomosc.mock.get_offers(status)
    lista = mock.get_offers(status if status in STATUSY_OFERT else None)
    wiersze = [{"o": o, "a": mock.analyze_offer(o.cena, o.metraz, o.czynsz_rynkowy, o.koszty_miesieczne)} for o in lista]
    ctx = {"wiersze": wiersze, "statusy": STATUSY_OFERT, "wybrany_status": status}
    return renderuj(request, "nieruchomosc/oferty.html", "nieruchomosc/partials/oferty_lista.html", ctx)


def kalkulator(request):
    """Analiza opłacalności z podglądem na żywo (GET z parametrami → fragment wyniku)."""
    dane = request.GET if request.GET.get("cena") else None
    form = f.AnalizaForm(dane, initial={"miesiace_najmu": 11})
    analiza = None
    if dane and form.is_valid():
        d = form.cleaned_data
        # TODO(backend): nieruchomosc.mock.analyze_offer(...)
        analiza = mock.analyze_offer(d["cena"], d["metraz"], d["czynsz_rynkowy"], d["koszty_miesieczne"], d["miesiace_najmu"])
    ctx = {"form": form, "analiza": analiza, "liczono": bool(dane)}
    return renderuj(request, "nieruchomosc/kalkulator.html", "nieruchomosc/partials/analiza.html", ctx)


def oferta(request, id):
    o = albo_404(mock.get_offer(id))
    a = mock.analyze_offer(o.cena, o.metraz, o.czynsz_rynkowy, o.koszty_miesieczne)
    return render(request, "nieruchomosc/oferta.html", {"o": o, "analiza": a, "liczono": True, "statusy": STATUSY_OFERT})


def ogledziny(request, id):
    o = albo_404(mock.get_offer(id))
    return _strona_formularza(request, f.OgledzinyForm, "nieruchomosc/ogledziny.html", {"o": o},
                              initial={"data": timezone.localdate()}, tytul="Oględziny")


def zakup(request, id):
    o = albo_404(mock.get_offer(id))
    return _strona_formularza(request, f.ZakupForm, "nieruchomosc/zakup.html", {"o": o},
                              initial={"cena_koncowa": o.cena}, tytul="Zakup")


def oferta_odrzuc(request, id):
    o = albo_404(mock.get_offer(id))
    return _formularz_w_dialogu(request, f.OdrzucForm, f"Odrzuć: {o.tytul}")


# ------------------------------------------------------------------ własny dom

def dom(request):
    # TODO(backend): nieruchomosc.mock.get_plots(), get_house_plan()
    dzialki = [{"d": d, "pasuje": mock.analyze_plot(d)[1]} for d in mock.get_plots()]
    return render(request, "nieruchomosc/dom.html", {"dzialki": dzialki, "plan": mock.get_house_plan()})


def dzialka(request, id):
    d = albo_404(mock.get_plot(id))
    oceny, pasuje = mock.analyze_plot(d)
    return render(request, "nieruchomosc/dzialka.html", {"d": d, "oceny": oceny, "pasuje": pasuje})


def dzialka_odrzuc(request, id):
    d = albo_404(mock.get_plot(id))
    return _formularz_w_dialogu(request, f.OdrzucForm, f"Odrzuć działkę: {d.lokalizacja}")


def plan(request):
    p = mock.get_house_plan()
    etapy = mock.get_build_stages()
    return render(request, "nieruchomosc/plan.html", {
        "plan": p, "koszt_etapow": sum((e.koszt_plan for e in etapy), Decimal(0)),
    })


def budowa(request):
    etapy = mock.get_build_stages()
    return render(request, "nieruchomosc/budowa.html", {
        "etapy": etapy, "suma": sum((e.koszt_plan for e in etapy), Decimal(0)), "plan": mock.get_house_plan(),
    })


def budowa_dodaj(request):
    return _formularz_w_dialogu(request, f.EtapForm, "Nowy etap budowy")


def przeprowadzka(request):
    return render(request, "nieruchomosc/przeprowadzka.html", {"pozycje": mock.get_moving_protocol()})
