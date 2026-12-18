"""Widoki magazynu. Dane wyłącznie z magazyn.mock (patrz BACKEND_TODO.md)."""

from __future__ import annotations



from django.http import Http404
from django.shortcuts import render

from wspolne import mock as wspolne_mock
from wspolne.utils import KOMUNIKAT_ZAPISU, albo_404, czy_htmx, dialog, fragment, renderuj, zapis_stub

from . import forms as f
from . import mock


def _int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _post(request):
    return request.POST if request.method == "POST" else None


def _pliki(request):
    return request.FILES if request.method == "POST" else None


# ------------------------------------------------------------------ moduł

def index(request):
    ctx = {
        "ponizej_minimum": mock.get_low_stock(),
        "konczace_sie": mock.get_expiring(7),
        "po_terminie": [w for w in mock.get_loans(True) if w.po_terminie],
        "gwarancje_konczace": [g for g in mock.get_warranties() if g.status == "konczy_sie"],
        "liczba_przedmiotow": len(mock.get_items()),
    }
    return render(request, "magazyn/index.html", ctx)


# ------------------------------------------------------------------ dodawanie

def dodaj(request):
    """DODAWANIE DO MAGAZYNU → Metoda dodania."""
    return render(request, "magazyn/dodaj.html")


def szkice(request, zrodlo):
    """Maile / link / paragon → Szkice do zatwierdzenia (poprawka i akceptacja)."""
    if zrodlo not in mock.ZRODLA_SZKICOW:
        raise Http404("Nieznane źródło.")
    form_cls = {"link": f.LinkForm, "paragon": f.ParagonForm}.get(zrodlo)
    ctx = {"zrodlo": zrodlo, "nazwa_zrodla": mock.ZRODLA_SZKICOW[zrodlo]}
    if request.method == "POST" and form_cls:
        form = form_cls(request.POST, request.FILES)
        ctx["form"] = form
        if form.is_valid():
            # TODO(backend): parser linku / OCR paragonu tworzy szkice; tu przykładowe.
            ctx["szkice"] = mock.get_drafts(zrodlo)
            ctx["komunikat"] = "Rozpoznanie niezaimplementowane (backend): pokazano przykładowe szkice."
            return fragment(request, "magazyn/partials/szkice_lista.html", ctx, "Szkice")
        return fragment(request, "magazyn/partials/szkice_zrodlo.html", ctx, ctx["nazwa_zrodla"])
    ctx["form"] = form_cls() if form_cls else None
    ctx["szkice"] = mock.get_drafts(zrodlo) if zrodlo == "mail" else []
    return render(request, "magazyn/szkice.html", ctx)


def czy_jest(request):
    """Manualne wpisanie / zatwierdzony szkic → Przedmiot już jest?"""
    nazwa = request.GET.get("nazwa", "").strip()
    form = f.SzukajNazwyForm(request.GET if nazwa else None)
    ctx = {"form": form, "nazwa": nazwa, "parametry": request.GET.urlencode()}
    if nazwa and form.is_valid():
        # TODO(backend): magazyn.mock.search_items(q)
        ctx["dopasowania"] = mock.search_items(nazwa)
    return renderuj(request, "magazyn/czy_jest.html", "magazyn/partials/czy_jest_wyniki.html", ctx)


def _initial_partii(request) -> dict:
    init = {}
    for k in ("ilosc", "cena", "nazwa", "ean"):
        if request.GET.get(k):
            init[k] = request.GET[k]
    return init


def nowy(request):
    """Przedmiot już jest? nie → Nowy przedmiot → partia → lokalizacja → gwarancja → zapis."""
    form = f.NowyPrzedmiotForm(_post(request), _pliki(request), initial=_initial_partii(request))
    if request.method == "POST":
        return zapis_stub(request, form, ctx={"przycisk": "Zapisz przedmiot"},
                          po_zapisie="magazyn/partials/po_dodaniu.html")
    return render(request, "magazyn/nowy.html", {"form": form})


def partia(request, id):
    """Przedmiot już jest? tak / lista zakupów → Nowa partia → lokalizacja → gwarancja → zapis + ruch."""
    przedmiot = albo_404(mock.get_item(id))
    init = _initial_partii(request)
    init.setdefault("lokalizacja", przedmiot.lokalizacja_id)
    form = f.PartiaForm(_post(request), _pliki(request), initial=init)
    ctx = {"form": form, "przedmiot": przedmiot, "przycisk": "Zapisz partię"}
    if request.method == "POST":
        return zapis_stub(request, form, ctx=ctx, po_zapisie="magazyn/partials/po_dodaniu.html")
    return render(request, "magazyn/partia.html", ctx)


def lista_zakupow(request):
    """Lista zakupów: odhaczone pozycje → nowa partia (przedmiot znany)."""
    # TODO(backend): magazyn.mock.get_shopping_list()
    return render(request, "magazyn/lista_zakupow.html", {"pozycje": mock.get_shopping_list()})


def dodaj_do_listy(request, id):
    """„Dodać do listy zakupów?” tak → fragment z potwierdzeniem (atrapa)."""
    przedmiot = albo_404(mock.get_item(id))
    if request.method != "POST":
        return fragment(request, "magazyn/partials/dodaj_do_listy.html", {"przedmiot": przedmiot}, "Lista zakupów")
    # TODO(backend): dopisanie pozycji do listy zakupów (add_to_shopping_list(przedmiot_id, ilosc)).
    return fragment(request, "magazyn/partials/dodaj_do_listy.html",
                    {"przedmiot": przedmiot, "potwierdzenie": KOMUNIKAT_ZAPISU}, "Lista zakupów")


# ------------------------------------------------------------------ usuwanie

def usun_wybor(request):
    """USUWANIE Z MAGAZYNU → Wybór rzeczy: skan, wyszukiwarka, lista."""
    q = request.GET.get("q", "").strip()
    kod = request.GET.get("kod", "").strip()
    if kod:
        przedmioty = mock.find_by_code(kod)
    elif q:
        przedmioty = mock.search_items(q)
    else:
        przedmioty = [p for p in mock.get_items() if p.ilosc > 0]
    ctx = {"przedmioty": przedmioty, "q": q, "kod": kod}
    return renderuj(request, "magazyn/usun_wybor.html", "magazyn/partials/usun_lista.html", ctx)


def usun(request, id):
    """Kilka partii? → partia → ilość → powód → zapis ruchu → Ma dokumenty? → Poniżej minimum? → koniec z cofnij."""
    przedmiot = albo_404(mock.get_item(id))
    if przedmiot.ilosc <= 0:
        return render(request, "magazyn/usun.html", {"przedmiot": przedmiot, "brak": True})
    form = f.UsunForm(_post(request), przedmiot=przedmiot)
    ctx = {"form": form, "przedmiot": przedmiot, "kilka_partii": len([p for p in przedmiot.partie if p.ilosc > 0]) > 1,
           "przycisk": "Usuń z magazynu"}
    if request.method == "POST":
        if form.is_valid() and form.cleaned_data["powod"] == "wypozyczenie":
            # Powód: wypożyczenie → przejście do Wypożyczeń
            return fragment(request, "magazyn/partials/przejdz_do_wypozyczen.html", ctx, "Wypożyczenie")
        if form.is_valid():
            b = next(p for p in przedmiot.partie if p.id == form.cleaned_data["partia"])
            ile = b.ilosc if form.cleaned_data["calosc"] == "calosc" else form.cleaned_data["ilosc"]
            ctx.update(
                pozostanie=przedmiot.ilosc - ile,
                ponizej_po=przedmiot.minimum > 0 and (przedmiot.ilosc - ile) < przedmiot.minimum,
                korekta=form.cleaned_data["powod"] == "korekta",
            )
        return zapis_stub(request, form, ctx=ctx, po_zapisie="magazyn/partials/po_usunieciu.html")
    return render(request, "magazyn/usun.html", ctx)


# ------------------------------------------------------------------ wypożyczenia

def wypozyczenia(request):
    """WYPOŻYCZENIA → Akcja; lista aktywnych, po terminie na górze."""
    # TODO(backend): magazyn.mock.get_loans(aktywne=True)
    ctx = {"aktywne": mock.get_loans(True), "zakonczone": mock.get_loans(False)}
    return render(request, "magazyn/wypozyczenia.html", ctx)


def wypozyczenie_nowe(request):
    """Nowe wypożyczenie → Kto wypożycza? → formularz kierunku."""
    kierunek = request.GET.get("kierunek", "")
    if kierunek not in ("ode_mnie", "od_kogos"):
        return render(request, "magazyn/wypozyczenie_kierunek.html")
    init = {}
    if request.GET.get("przedmiot"):
        init["przedmiot"] = request.GET["przedmiot"]
    form = f.WypozyczenieForm(_post(request), _pliki(request), kierunek=kierunek, initial=init)
    ctx = {"form": form, "kierunek": kierunek, "przycisk": "Zapisz wypożyczenie"}
    if request.method == "POST":
        return zapis_stub(request, form, ctx=ctx, po_zapisie="magazyn/partials/po_wypozyczeniu.html")
    return render(request, "magazyn/wypozyczenie_nowe.html", ctx)


def zwrot_wybor(request):
    """Zwrot → Wybór wypożyczenia: lista aktywnych lub skan QR."""
    kod = request.GET.get("kod", "").strip()
    aktywne = mock.get_loans(True)
    if kod:
        ids = {p.id for p in mock.find_by_code(kod)}
        aktywne = [w for w in aktywne if w.przedmiot_id in ids]
    return renderuj(request, "magazyn/zwrot_wybor.html", "magazyn/partials/zwrot_lista.html",
                    {"aktywne": aktywne, "kod": kod})


def zwrot(request, id):
    """Stan przy zwrocie → Zamknięcie: rzecz wraca na miejsce, przypomnienia anulowane."""
    w = albo_404(mock.get_loan(id))
    form = f.ZwrotForm(_post(request), _pliki(request))
    ctx = {"form": form, "w": w, "przycisk": "Zamknij wypożyczenie"}
    if request.method == "POST":
        return zapis_stub(request, form, ctx=ctx, po_zapisie="magazyn/partials/po_zwrocie.html")
    return render(request, "magazyn/zwrot.html", ctx)


def przedluz(request, id):
    """Przedłużenie terminu → nowa data zwrotu, przeliczenie przypomnień (okno dialogowe)."""
    w = albo_404(mock.get_loan(id))
    form = f.PrzedluzForm(_post(request), obecny_termin=w.termin_zwrotu)
    ctx = {"form": form, "w": w, "przycisk": "Przedłuż", "w_dialogu": czy_htmx(request)}
    if request.method == "POST":
        return zapis_stub(request, form, ctx=ctx, partial_formularza="magazyn/partials/przedluz.html")
    return dialog(request, "magazyn/partials/przedluz.html", ctx, "Przedłużenie terminu")


# ------------------------------------------------------------------ szukanie

def szukaj(request):
    """SZUKANIE RZECZY → Sposób szukania → Ile wyników? (0 / 1 / wiele)."""
    sposob = request.GET.get("sposob", "nazwa")
    if sposob not in ("nazwa", "skan", "filtr"):
        sposob = "nazwa"
    q = request.GET.get("q", "").strip()
    kod = request.GET.get("kod", "").strip()
    kategoria = request.GET.get("kategoria", "")
    tag = request.GET.get("tag", "")
    lokalizacja = _int(request.GET.get("lokalizacja"))
    szukano = False
    wyniki = []
    if sposob == "nazwa" and q:
        szukano, wyniki = True, mock.search_items(q)
    elif sposob == "skan" and kod:
        szukano, wyniki = True, mock.find_by_code(kod)
    elif sposob == "filtr" and (kategoria or tag or lokalizacja):
        szukano, wyniki = True, mock.get_items(kategoria or None, tag or None, lokalizacja)
    ctx = {
        "sposob": sposob, "q": q, "kod": kod, "kategoria": kategoria, "tag": tag, "lokalizacja": lokalizacja,
        "szukano": szukano, "wyniki": wyniki,
        "kategorie": mock.get_categories(), "tagi": mock.get_tags(),
        "lokalizacje": [(l.id, wspolne_mock.sciezka_lokalizacji(l.id)) for l in mock.get_locations()],
    }
    if szukano and not wyniki:
        ctx["historia"] = mock.get_past_history(q or kod)
        ctx["podpowiedzi"] = mock.suggest_names(q)
    if szukano and len(wyniki) == 1:
        ctx.update(_karta_ctx(wyniki[0]))
    return renderuj(request, "magazyn/szukaj.html", "magazyn/partials/szukaj_wyniki.html", ctx)


def podpowiedzi(request):
    """Podpowiedzi przy pisaniu (literówki OK)."""
    q = request.GET.get("q", "")
    return fragment(request, "magazyn/partials/podpowiedzi.html", {"podpowiedzi": mock.suggest_names(q), "q": q},
                    "Podpowiedzi")


def _karta_ctx(p: mock.Przedmiot) -> dict:
    return {
        "p": p,
        "ruchy": mock.get_movements(p.id),
        "wypozyczenie": mock.get_item_loan(p.id),
        "gwarancja": mock.get_item_warranty(p.id),
        "typy_ruchu": mock.TYPY_RUCHU,
    }


def karta(request, id):
    """Karta przedmiotu: lokalizacja, zdjęcia, status, Co dalej?"""
    p = albo_404(mock.get_item(id))
    return render(request, "magazyn/karta.html", _karta_ctx(p))


def przenies(request, id):
    """Co dalej? → Przenieś / Nie ma tam: popraw lokalizację (okno dialogowe)."""
    p = albo_404(mock.get_item(id))
    tryb = request.GET.get("tryb", "przenies")
    tytul = "Popraw lokalizację" if tryb == "popraw" else "Przenieś"
    form = f.PrzeniesForm(_post(request))
    ctx = {"form": form, "p": p, "tryb": tryb, "tytul": tytul, "przycisk": tytul, "w_dialogu": czy_htmx(request)}
    if request.method == "POST":
        return zapis_stub(request, form, ctx=ctx, partial_formularza="magazyn/partials/przenies.html")
    return dialog(request, "magazyn/partials/przenies.html", ctx, tytul)


# ------------------------------------------------------------------ gwarancje

def gwarancje(request):
    """RZECZY Z GWARANCJĄ → Co robisz? + lista sortowana po końcu ochrony."""
    # TODO(backend): magazyn.mock.get_warranties()
    ctx = {"gwarancje": mock.get_warranties(), "statusy": mock.STATUSY_GWARANCJI,
           "otwarte_reklamacje": [r for r in mock.get_claims() if r.status in ("zgloszone", "w_naprawie")]}
    return render(request, "magazyn/gwarancje.html", ctx)


def gwarancja_dodaj(request):
    """Dodaj gwarancję do istniejącej rzeczy → dokumenty → terminy → przypomnienia → zapis."""
    init = {"przedmiot": request.GET["przedmiot"]} if request.GET.get("przedmiot") else {}
    form = f.GwarancjaForm(_post(request), _pliki(request), initial=init)
    if request.method == "POST":
        return zapis_stub(request, form, ctx={"przycisk": "Zapisz gwarancję"})
    return render(request, "magazyn/gwarancja_dodaj.html", {"form": form})


def reklamacja_nowa(request):
    """Zgłoś reklamację / naprawę → wybór rzeczy (tylko z ważną ochroną) → opis zgłoszenia."""
    init = {"gwarancja": request.GET["gwarancja"]} if request.GET.get("gwarancja") else {}
    form = f.ReklamacjaForm(_post(request), initial=init)
    if request.method == "POST":
        return zapis_stub(request, form, ctx={"przycisk": "Zgłoś"}, po_zapisie="magazyn/partials/po_reklamacji.html")
    return render(request, "magazyn/reklamacja_nowa.html", {"form": form})


def reklamacje(request):
    # TODO(backend): magazyn.mock.get_claims()
    ctx = {"reklamacje": mock.get_claims(), "statusy": mock.STATUSY_REKLAMACJI,
           "gwarancje": {g.id: g for g in mock.get_warranties() + mock.get_warranties(archiwum=True)}}
    return render(request, "magazyn/reklamacje.html", ctx)


def reklamacja_status(request, id):
    """Status: zgłoszone / w naprawie / naprawione (zaktualizuj terminy) / odrzucone (okno dialogowe)."""
    r = albo_404(mock.get_claim(id))
    form = f.StatusReklamacjiForm(_post(request), initial={"status": r.status, "notatka": r.notatka})
    ctx = {"form": form, "r": r, "przycisk": "Zapisz status", "w_dialogu": czy_htmx(request)}
    if request.method == "POST":
        return zapis_stub(request, form, ctx=ctx, partial_formularza="magazyn/partials/reklamacja_status.html")
    return dialog(request, "magazyn/partials/reklamacja_status.html", ctx, "Status reklamacji")


def archiwum(request):
    """Archiwum: wygasłe i zakończone."""
    ctx = {"gwarancje": mock.get_warranties(archiwum=True), "statusy": mock.STATUSY_GWARANCJI,
           "zakonczone_reklamacje": [r for r in mock.get_claims() if r.status in ("naprawione", "odrzucone")],
           "statusy_reklamacji": mock.STATUSY_REKLAMACJI}
    return render(request, "magazyn/archiwum.html", ctx)


