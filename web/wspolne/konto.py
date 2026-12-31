"""Lokalne konto właściciela — używane TYLKO w trybie bez bazy (settings.NF_BAZA = False).

Plik settings.NF_KONTO_PLIK (domyślnie <repo>/lokalne/konto_wlasciciela.json, poza Gitem):
    {"login": "Owner", "rola": "wlasciciel", "haslo_hash": "<make_password(...)>"}
Aplikacja zna tylko hash hasła. Po zalogowaniu rola trafia do podpisanej sesji
(SESSION_ENGINE = signed_cookies), więc działa także bez trybu podglądu.

Z bazą logowanie idzie przez konta Django (wspolne/osoby.py). Ten moduł można usunąć,
gdy każde wdrożenie będzie miało bazę.
"""

from __future__ import annotations

import json
from pathlib import Path

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password

SESJA_ROLA = "nf_rola"
SESJA_LOGIN = "nf_login"
_ROLE = ("gosc", "wlasciciel")


def _konto() -> dict | None:
    plik = getattr(settings, "NF_KONTO_PLIK", None)
    if not plik or not Path(plik).is_file():
        return None
    try:
        dane = json.loads(Path(plik).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not dane.get("login") or not dane.get("haslo_hash") or dane.get("rola", "wlasciciel") not in _ROLE:
        return None
    return dane


def uwierzytelnij(login: str, haslo: str) -> dict | None:
    """{"login", "rola"} przy zgodnym loginie i haśle, inaczej None.
    Przy złym loginie i tak liczymy hash, żeby czas odpowiedzi nie zdradzał loginu."""
    konto = _konto()
    if konto is None or login != konto["login"]:
        check_password(haslo, make_password(None))
        return None
    if not check_password(haslo, konto["haslo_hash"]):
        return None
    return {"login": konto["login"], "rola": konto.get("rola", "wlasciciel")}


def zaloguj(request, dane: dict, zapamietaj: bool) -> None:
    request.session.cycle_key()  # nowy identyfikator sesji po zalogowaniu
    request.session[SESJA_ROLA] = dane["rola"]
    request.session[SESJA_LOGIN] = dane["login"]
    request.session.set_expiry(60 * 60 * 24 * 30 if zapamietaj else 0)  # 30 dni albo do zamknięcia przeglądarki


def wyloguj(request) -> None:
    request.session.flush()


def zalogowany(request) -> str | None:
    sesja = getattr(request, "session", None)
    return sesja.get(SESJA_LOGIN) if sesja is not None else None


def rola_z_sesji(request) -> str | None:
    sesja = getattr(request, "session", None)
    r = sesja.get(SESJA_ROLA) if sesja is not None else None
    return r if r in _ROLE else None
