"""Poziomy dostępu NocturneForge (makieta bez bazy, z kontraktem dla backendu).

Role: anonim < gosc (grupy rodzina / znajomi) < wlasciciel.
Zasada: domyślnie odmów. Widok bez wpisu w rejestrze jest tylko dla właściciela.

- GOSC_ZAWSZE: moduły, które widzi każdy gość (Prezenty, Kalendarz).
- DO_PRZYZNANIA: moduły z gotowym widokiem gościa, które można imiennie przyznać.
  Przyznanie modułu spoza tego zbioru nic nie daje.
- WIDOKI_GOSCIA: które widoki (url_name) w module mają wersję gościa. Reszta modułu
  zostaje tylko dla właściciela.
- DLA_WSZYSTKICH: widoki dostępne także dla anonima (każdy dostaje własną wersję).

Rola pochodzi z podpisanej sesji po zalogowaniu na lokalne konto (wspolne/konto.py).
W trybie podglądu (settings.NF_PODGLAD_ROLI) ciasteczka nf_rola / nf_osoba mają pierwszeństwo.
Bez sesji i bez podglądu każdy jest anonimem.
"""

from __future__ import annotations

from django.conf import settings

from . import konto, mock
from .nav import MODULY

POZIOMY = ("anonim", "gosc", "wlasciciel")
ANONIM, GOSC, WLASCICIEL = POZIOMY

GOSC_ZAWSZE = frozenset({"prezenty", "kalendarz"})
DO_PRZYZNANIA = frozenset({"biblioteka", "jedzenie", "wiedza"})

WIDOKI_GOSCIA: dict[str, frozenset[str]] = {
    "prezenty": frozenset({"index", "pozycja", "kupuje", "cofnij", "nie_wiem", "mam", "pomysly"}),
    "kalendarz": frozenset({"index", "miesiac"}),
    "biblioteka": frozenset({"index", "polecanie"}),
    "jedzenie": frozenset({"index", "przepisy", "przepis"}),
    "wiedza": frozenset({"index", "certyfikat"}),
}

# Wyjątki per view_name: dostępne dla każdego (anonim też).
DLA_WSZYSTKICH = frozenset({
    "wspolne:index",  # anonim: wizytówka, gość: swoje moduły, właściciel: wszystko
    "wspolne:logowanie",
    "wspolne:wylogowanie",
    "wspolne:robots",
    "wspolne:podglad_roli",  # 404, gdy NF_PODGLAD_ROLI jest wyłączone
    "wspolne:o_projekcie",  # opis techniczny dla rekrutera, bez danych użytkownika
    # Kalendarz bez logowania: tylko zajęty / wolny (bez tytułów) i zaproszenie na wydarzenie.
    "kalendarz:sprawdz",
    "kalendarz:zaproszenie",
})

# Linki gości do prezentów (/prezenty/g/<token>/...): token sprawdza sam widok,
# a rola gościa z tokenu obowiązuje wyłącznie w aplikacji prezenty.
PREFIKS_TOKENU = "prezenty:g_"

COOKIE_ROLA = "nf_rola"
COOKIE_OSOBA = "nf_osoba"

# Każdy moduł do przyznania musi mieć widok gościa.
assert DO_PRZYZNANIA <= WIDOKI_GOSCIA.keys()
assert GOSC_ZAWSZE <= WIDOKI_GOSCIA.keys()


def _podglad() -> bool:
    return bool(getattr(settings, "NF_PODGLAD_ROLI", False))


def rola(request) -> str:
    """Rola bieżącego żądania: anonim / gosc / wlasciciel.

    TODO(backend): request.user + grupy rodzina/znajomi + uprawnienia osoby
    (właściciel = konto z flagą właściciela, gość = członek grupy rodzina lub znajomi).
    """
    if hasattr(request, "_nf_rola"):
        return request._nf_rola
    wynik = konto.rola_z_sesji(request) or ANONIM  # zalogowany na lokalne konto (podpisana sesja)
    if _podglad():
        r = request.COOKIES.get(COOKIE_ROLA, "")
        if r in POZIOMY:
            wynik = r  # podgląd roli ma pierwszeństwo (tylko tryb deweloperski)
    request._nf_rola = wynik
    return wynik


def osoba(request) -> mock.Osoba | None:
    """Gość, który ogląda stronę (None dla właściciela, anonima i gościa bez wpisu).

    TODO(backend): request.user + grupy rodzina/znajomi + uprawnienia osoby
    (osoba = profil zalogowanego gościa z przyznaniami i datą ważności).
    """
    if rola(request) != GOSC or not _podglad():
        return None
    try:
        return mock.get_osoba(int(request.COOKIES.get(COOKIE_OSOBA, "")))
    except ValueError:
        return None


def przyznane(o: mock.Osoba | None) -> frozenset[str]:
    """Moduły dodatkowe osoby, które realnie działają: tylko z DO_PRZYZNANIA i tylko przed wygaśnięciem."""
    if o is None or o.wygasla:
        return frozenset()
    return frozenset(o.moduly_dodatkowe) & DO_PRZYZNANIA


def moduly_dostepne(request) -> set[str]:
    """app_name modułów, które bieżąca osoba może otworzyć.

    TODO(backend): request.user + grupy rodzina/znajomi + uprawnienia osoby.
    """
    r = rola(request)
    if r == WLASCICIEL:
        return {m.app for m in MODULY}
    if r == GOSC:
        return set(GOSC_ZAWSZE | przyznane(osoba(request)))
    return set()


def jest_wlascicielem(request) -> bool:
    return rola(request) == WLASCICIEL


def dozwolone(request, view_name: str) -> bool:
    """Czy bieżąca rola może otworzyć widok o tej nazwie (app:url_name)."""
    if view_name in DLA_WSZYSTKICH:
        return True
    r = rola(request)
    if r == WLASCICIEL:
        return True
    if r == ANONIM:
        return False
    app, _, nazwa = view_name.partition(":")
    return app in moduly_dostepne(request) and nazwa in WIDOKI_GOSCIA.get(app, frozenset())


def osoby_z_dostepem_do(app: str) -> list[mock.Osoba]:
    """Kto (poza właścicielem) widzi moduł — do etykiety „Widoczne dla: …”."""
    return [o for o in mock.get_osoby_z_dostepem() if app in przyznane(o)]


OPIS_WIDOKU_GOSCIA = {
    "prezenty": "lista życzeń, preferencje i rezerwacje (rezerwacji Ty nie widzisz)",
    "kalendarz": "zajęty / wolny oraz wydarzenia „udostępnione” (tytuł i czas); niezalogowani: tylko zajęty / wolny i zaproszenie",
    "biblioteka": "„Co już mam” (tytuł, typ, autor, rok) i polecanie",
    "jedzenie": "przepisy oznaczone „udostępniony” (bez makro, planu, spiżarni i zakupów)",
    "wiedza": "portfolio certyfikatów (bez materiałów, samooceny i planu nauki)",
}


def etykieta_widocznosci(view_name: str) -> str:
    """Tekst etykiety dla właściciela na ekranach, które mają wersję gościa ("" = brak etykiety)."""
    app, _, nazwa = view_name.partition(":")
    if nazwa not in WIDOKI_GOSCIA.get(app, frozenset()):
        return ""
    opis = OPIS_WIDOKU_GOSCIA.get(app, "")
    if app in GOSC_ZAWSZE:
        kto = "wszystkich gości" if app != "prezenty" else "wszystkich gości i linków z tokenem"
        return f"Widoczne dla {kto}: {opis}"
    osoby = osoby_z_dostepem_do(app)
    if not osoby:
        return "Niewidoczne dla gości (nikt nie ma przyznanego modułu)"
    return f"Widoczne dla: {', '.join(o.nazwa for o in osoby)} — {opis}"
