"""Widoki panelu prezentowego. Dane wyłącznie z prezenty.mock (patrz BACKEND_TODO.md).

Role:
- właściciel: zarządzanie listą (bez żadnych informacji o rezerwacjach); może otworzyć widoki
  gościa, ale wtedy bez stanu rezerwacji i bez przycisku „Kupuję to”,
- gość (rola z wspolne.dostep albo link z tokenem /prezenty/g/<token>/…): lista, rezerwacje,
  „Nie wiem, co kupić”, „Tego już mam”, pomysły ogólne.

Linki z tokenem: middleware je przepuszcza (PREFIKS_TOKENU), token sprawdza dekorator z_tokenem.
Każda odpowiedź na stronie z tokenem ma nagłówek Referrer-Policy: no-referrer.
"""

from __future__ import annotations

from functools import wraps

from django.core import signing
from django.http import Http404
from django.shortcuts import render
from django.urls import reverse

from wspolne import dostep
from wspolne.utils import KOMUNIKAT_ZAPISU, albo_404, czy_htmx, dialog, fragment, renderuj, zapis_stub

from . import forms as f
from . import mock, tokeny

FORM_DIALOG = "prezenty/partials/form_dialog.html"

# Podpisane ciasteczko z rezerwacjami tej przeglądarki: "rez_id:pomysl_id,rez_id:pomysl_id".
COOKIE_REZ = "nf_prezenty_rez"
SOL_REZ = "nf-prezenty-rezerwacje"


# ------------------------------------------------------------------ dekoratory i pomocnicze

def bez_referera(widok):
    """Referrer-Policy: no-referrer — token w adresie nie może wyciec w nagłówku Referer."""

    @wraps(widok)
    def opakowanie(request, *args, **kwargs):
        odp = widok(request, *args, **kwargs)
        odp["Referrer-Policy"] = "no-referrer"
        return odp

    return opakowanie


def z_tokenem(widok):
    """Sprawdza token linku dla gości; zły / wygasły / zmieniony / unieważniony → 403 w motywie."""

    @wraps(widok)
    @bez_referera
    def opakowanie(request, token, *args, **kwargs):
        link = tokeny.sprawdz_token(token)
        if link is None:
            return render(request, "prezenty/gosc/link_niewazny.html", status=403)
        return widok(request, token, *args, **kwargs)

    return opakowanie


def _wlasciciel(request) -> bool:
    return dostep.rola(request) == dostep.WLASCICIEL


def _odmowa(request):
    return render(request, "403.html", status=403)


def _info_wlasciciela(request, token):
    """Właściciel w dialogu rezerwacji: GET → informacja (200, bez stanu rezerwacji), POST → 403."""
    if request.method == "POST":
        return _odmowa(request)
    ctx = {"token": token, "tytul": "Rezerwacje", "w_dialogu": czy_htmx(request)}
    return dialog(request, "prezenty/gosc/partials/info_wlasciciela.html", ctx, "Rezerwacje")


def _moje_rezerwacje(request) -> dict[int, int]:
    """{rezerwacja_id: pomysl_id} z podpisanego ciasteczka tej przeglądarki."""
    try:
        surowe = request.get_signed_cookie(COOKIE_REZ, default="", salt=SOL_REZ)
    except signing.BadSignature:
        return {}
    wynik = {}
    for para in surowe.split(","):
        rez, _, pom = para.partition(":")
        if rez.isdigit() and pom.isdigit():
            wynik[int(rez)] = int(pom)
    return wynik


def _zapisz_rezerwacje(odp, rezerwacje: dict[int, int]) -> None:
    if not rezerwacje:
        odp.delete_cookie(COOKIE_REZ, path="/prezenty/")
        return
    wartosc = ",".join(f"{r}:{p}" for r, p in rezerwacje.items())
    odp.set_signed_cookie(COOKIE_REZ, wartosc, salt=SOL_REZ, max_age=365 * 24 * 3600,
                          path="/prezenty/", httponly=True, samesite="Lax")


def _ctx_goscia(request, token) -> dict:
    """Wspólny kontekst widoków gościa. podglad_wlasciciela: bez rezerwacji i bez „Kupuję to”."""
    wl = _wlasciciel(request)
    moje = {} if wl else _moje_rezerwacje(request)
    return {
        "token": token,
        "podglad_wlasciciela": wl,
        "moje_pomysly": {p: r for r, p in moje.items()},  # pomysl_id -> rezerwacja_id
    }


def _formularz_w_dialogu(request, form_cls, tytul, initial=None, ctx=None, **kw):
    """GET: okno z formularzem. POST: zapis-atrapa (podmienia sam <form>)."""
    form = form_cls(request.POST if request.method == "POST" else None, initial=initial)
    ctx = {**(ctx or {}), "w_dialogu": czy_htmx(request)}
    if request.method == "POST":
        return zapis_stub(request, form, ctx=ctx, tytul=tytul, **kw)
    return dialog(request, FORM_DIALOG, {**ctx, "form": form, "tytul": tytul}, tytul)


# ------------------------------------------------------------------ widoki gościa (wspólna implementacja)

def _gosc_index(request, token=None):
    ctx = _ctx_goscia(request, token)
    # TODO(backend): prezenty.mock.get_gift_ideas_guest(z_rezerwacjami=not właściciel)
    wszystkie = mock.get_gift_ideas_guest(z_rezerwacjami=not ctx["podglad_wlasciciela"])
    kategorie = sorted({p.kategoria for p in wszystkie})
    filtr = f.FiltrGosciaForm(request.GET or None, kategorie=kategorie)
    lista = wszystkie
    if filtr.is_valid():
        kat, budzet = filtr.cleaned_data["kategoria"], filtr.cleaned_data["budzet"]
        lista = [p for p in lista if (not kat or p.kategoria == kat)
                 and (budzet is None or p.cena_od is None or p.cena_od <= budzet)]
    ctx.update(
        pozycje=lista,
        filtr=filtr,
        okazja=mock.get_next_occasion(),  # TODO(backend): z kalendarza
        preferencje=mock.get_preferences(),
        pusta=not wszystkie,
    )
    return renderuj(request, "prezenty/gosc/lista.html", "prezenty/gosc/partials/lista.html", ctx)


def _gosc_pozycja(request, token, id):
    ctx = _ctx_goscia(request, token)
    p = albo_404(mock.get_gift_idea_guest(id, z_rezerwacjami=not ctx["podglad_wlasciciela"]))
    ctx["p"] = p
    return renderuj(request, "prezenty/gosc/pozycja.html", "prezenty/gosc/partials/karta.html", ctx)


def _gosc_kupuje(request, token, id):
    if _wlasciciel(request):
        return _info_wlasciciela(request, token)  # właściciel nie rezerwuje i nie poznaje stanu rezerwacji
    ctx = _ctx_goscia(request, token)
    p = albo_404(mock.get_gift_idea_guest(id))
    ctx.update(p=p, tytul="Kupuję to", w_dialogu=czy_htmx(request))
    if p.zarezerwowany:
        ctx["juz_zarezerwowane"] = True
        return dialog(request, "prezenty/gosc/partials/kupuje.html", ctx, "Kupuję to")
    form = f.KupujeForm(request.POST if request.method == "POST" else None)
    ctx["form"] = form
    if request.method == "POST" and form.is_valid():
        # TODO(backend): prezenty.mock.zarezerwuj(pomysl_id, nick)
        rez = mock.zarezerwuj(p.id, form.cleaned_data["nick"])
        ctx.update(komunikat=KOMUNIKAT_ZAPISU, rezerwacja=rez)
        odp = fragment(request, "prezenty/gosc/partials/kupuje_wynik.html", ctx, "Zarezerwowano")
        moje = _moje_rezerwacje(request)
        moje[rez.id] = p.id
        _zapisz_rezerwacje(odp, moje)
        return odp
    return dialog(request, "prezenty/gosc/partials/kupuje.html", ctx, "Kupuję to")


def _gosc_cofnij(request, token, id):
    if _wlasciciel(request):
        return _info_wlasciciela(request, token)
    moje = _moje_rezerwacje(request)
    if id not in moje:
        # Cofnąć można tylko z przeglądarki, która rezerwowała: POST → 403.
        # GET (okno potwierdzenia) → 404: w tej przeglądarce nie ma takiej rezerwacji.
        if request.method == "POST":
            return _odmowa(request)
        raise Http404("Brak takiej rezerwacji w tej przeglądarce.")
    ctx = _ctx_goscia(request, token)
    form = f.PotwierdzForm(request.POST if request.method == "POST" else None)
    ctx.update(form=form, rezerwacja_id=id, tytul="Cofnij rezerwację", w_dialogu=czy_htmx(request))
    if request.method == "POST" and form.is_valid():
        # TODO(backend): prezenty.mock.cofnij_rezerwacje(id)
        mock.cofnij_rezerwacje(id)
        ctx["komunikat"] = KOMUNIKAT_ZAPISU
        odp = fragment(request, "prezenty/gosc/partials/cofnij_wynik.html", ctx, "Rezerwacja cofnięta")
        moje.pop(id)
        _zapisz_rezerwacje(odp, moje)
        return odp
    return dialog(request, "prezenty/gosc/partials/cofnij.html", ctx, "Cofnij rezerwację")


def _gosc_nie_wiem(request, token=None):
    ctx = _ctx_goscia(request, token)
    form = f.NieWiemForm(request.GET if "budzet" in request.GET else None)
    ctx.update(form=form, propozycje=None)
    if form.is_valid():
        wl = ctx["podglad_wlasciciela"]
        widoczne = {p.id: p for p in mock.get_gift_ideas_guest(z_rezerwacjami=not wl)}
        pomin = set() if wl else {i for i, p in widoczne.items() if p.zarezerwowany}
        # TODO(backend): prezenty.mock.zaproponuj(budzet, okazja) — opcjonalnie agent przez Claude API
        wynik = mock.zaproponuj(form.cleaned_data["budzet"], form.cleaned_data["okazja"], pomin=pomin)
        ctx["propozycje"] = [widoczne[p.id] for p in wynik if p.id in widoczne]
    return renderuj(request, "prezenty/gosc/nie_wiem.html", "prezenty/gosc/partials/propozycje.html", ctx)


def _gosc_mam(request, token=None):
    ctx = _ctx_goscia(request, token)
    # TODO(backend): prezenty.mock.get_owned_for_guests()
    ctx["mam"] = mock.get_owned_for_guests()
    return render(request, "prezenty/gosc/mam.html", ctx)


def _gosc_pomysly(request, token=None):
    ctx = _ctx_goscia(request, token)
    # TODO(backend): prezenty.mock.get_general_ideas()
    ctx["pomysly"] = mock.get_general_ideas()
    return render(request, "prezenty/gosc/pomysly.html", ctx)


# ------------------------------------------------------------------ adresy bez tokenu (rola z dostep)

def index(request):
    if _wlasciciel(request):
        return _wlasciciel_index(request)
    return _gosc_index(request)


def pozycja(request, id):
    return _gosc_pozycja(request, None, id)


def kupuje(request, id):
    return _gosc_kupuje(request, None, id)


def cofnij(request, id):
    return _gosc_cofnij(request, None, id)


def nie_wiem(request):
    return _gosc_nie_wiem(request)


def mam(request):
    return _gosc_mam(request)


def pomysly(request):
    return _gosc_pomysly(request)


# ------------------------------------------------------------------ adresy z tokenem

@z_tokenem
def g_index(request, token):
    return _gosc_index(request, token)


@z_tokenem
def g_pozycja(request, token, id):
    return _gosc_pozycja(request, token, id)


@z_tokenem
def g_kupuje(request, token, id):
    return _gosc_kupuje(request, token, id)


@z_tokenem
def g_cofnij(request, token, id):
    return _gosc_cofnij(request, token, id)


@z_tokenem
def g_nie_wiem(request, token):
    return _gosc_nie_wiem(request, token)


@z_tokenem
def g_mam(request, token):
    return _gosc_mam(request, token)


@z_tokenem
def g_pomysly(request, token):
    return _gosc_pomysly(request, token)


# ------------------------------------------------------------------ właściciel (bez danych rezerwacji)

def _wlasciciel_index(request):
    status = request.GET.get("status", "")
    if status not in mock.STATUSY:
        status = ""
    # TODO(backend): prezenty.mock.get_gift_ideas_owner(status) — nigdy z rezerwacjami
    ctx = {
        "pozycje": mock.get_gift_ideas_owner(status or None),
        "status": status,
        "statusy": mock.STATUSY,
        "zrodla": mock.ZRODLA,
        "priorytety": mock.PRIORYTETY,
    }
    return renderuj(request, "prezenty/index.html", "prezenty/partials/lista.html", ctx)


def dodaj(request):
    return _formularz_w_dialogu(request, f.PomyslForm, "Nowa pozycja")


def edytuj(request, id):
    p = albo_404(mock.get_gift_idea_owner(id))
    initial = {"nazwa": p.nazwa, "kategoria": p.kategoria, "priorytet": p.priorytet, "cena_od": p.cena_od,
               "cena_do": p.cena_do, "link": p.link, "notatka": p.notatka}
    return _formularz_w_dialogu(request, f.PomyslForm, f"Edycja: {p.nazwa}", initial=initial)


def status(request, id):
    p = albo_404(mock.get_gift_idea_owner(id))
    return _formularz_w_dialogu(request, f.StatusForm, f"Status: {p.nazwa}", initial={"status": p.status})


def otrzymalem(request, id):
    p = albo_404(mock.get_gift_idea_owner(id))
    dokad = "biblioteka" if p.zrodlo == "biblioteka" else "magazyn"
    # TODO(backend): przeniesienie do Magazynu / Biblioteki + przypomnienie o podziękowaniu (Rzeczy okresowe)
    return _formularz_w_dialogu(
        request, f.OtrzymalemForm, f"Otrzymałem: {p.nazwa}", initial={"dokad": dokad, "przypomnij": True},
        ctx={"uwaga_zapisu": "Po wdrożeniu backendu pozycja trafi do wybranego modułu, "
                             "a przypomnienie o podziękowaniu do Rzeczy okresowych."},
    )


def zrodla(request):
    ust = mock.get_sources_settings()
    form = f.ZrodlaForm(
        request.POST if request.method == "POST" else None,
        initial={"elektronika": ust.elektronika, "biblioteka": ust.biblioteka,
                 "kategorie_magazynu": ust.kategorie_magazynu},
    )
    if request.method == "POST":
        return zapis_stub(request, form, tytul="Źródła automatyczne")
    # TODO(backend): prezenty.mock.get_auto_sources()
    return render(request, "prezenty/zrodla.html", {
        "form": form, "auto": mock.get_auto_sources(), "zrodla": mock.ZRODLA, "statusy": mock.STATUSY,
    })


def preferencje(request):
    pr = mock.get_preferences()
    form = f.PreferencjeForm(
        request.POST if request.method == "POST" else None,
        initial={
            "rozmiary": "\n".join(f"{k}: {v}" for k, v in pr.rozmiary.items()),
            "ulubione_kolory": ", ".join(pr.ulubione_kolory),
            "ulubione_marki": ", ".join(pr.ulubione_marki),
            "czego_nie_kupowac": "\n".join(pr.czego_nie_kupowac),
        },
    )
    if request.method == "POST":
        return zapis_stub(request, form, tytul="Rozmiary i preferencje")
    return render(request, "prezenty/preferencje.html", {"form": form})


def linki(request):
    uniewaznione = mock.get_revoked_links()
    wiersze = []
    for l in mock.get_guest_links():
        url = "" if l.id in uniewaznione else request.build_absolute_uri(
            reverse("prezenty:g_index", args=[tokeny.utworz_token(l)]))
        wiersze.append({"link": l, "url": url, "uniewazniony": l.id in uniewaznione})
    return render(request, "prezenty/linki.html", {"wiersze": wiersze})


def link_dodaj(request):
    form = f.LinkForm(request.POST if request.method == "POST" else None)
    ctx = {"form": form, "tytul": "Nowy link dla gości", "w_dialogu": czy_htmx(request)}
    if request.method == "POST" and form.is_valid():
        # TODO(backend): prezenty.mock.utworz_link(etykieta, waznosc_dni) — zapis linku
        link = mock.utworz_link(form.cleaned_data["etykieta"], form.cleaned_data["waznosc_dni"])
        ctx.update(komunikat=KOMUNIKAT_ZAPISU, link=link,
                   url=request.build_absolute_uri(reverse("prezenty:g_index", args=[tokeny.utworz_token(link)])))
        return fragment(request, "prezenty/partials/link_wynik.html", ctx, "Nowy link")
    if request.method == "POST":
        return fragment(request, "wspolne/partials/formularz.html", ctx, "Nowy link dla gości")
    return dialog(request, FORM_DIALOG, ctx, "Nowy link dla gości")


def link_uniewaznij(request, id):
    l = albo_404(mock.get_guest_link(id))
    # TODO(backend): dopisanie id do unieważnionych (mock.get_revoked_links())
    return _formularz_w_dialogu(request, f.PotwierdzForm, f"Unieważnij link: {l.etykieta}",
                                ctx={"przycisk": "Unieważnij"})
