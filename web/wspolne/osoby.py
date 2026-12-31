"""Osoby z dostępem i logowanie na konta Django.

Z bazą (settings.NF_BAZA): konta Django w grupach rodzina / znajomi + przydziały (models.Osoba, models.Przydzial).
Bez bazy: przykładowe osoby z mock.py (tylko odczyt).
Widoki i szablony dostają w obu trybach tę samą strukturę mock.Osoba.
"""

from __future__ import annotations

from datetime import date

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.text import slugify

from . import mock
from .models import Osoba, Przydzial

KOMUNIKAT_BLOKADY = "Za dużo błędnych prób. Odczekaj 15 minut i spróbuj ponownie."


# ------------------------------------------------------------------ odczyt

def _konta():
    """Konta gości: w grupie rodzina lub znajomi, aktywne, bez właściciela."""
    return (get_user_model().objects
            .filter(groups__name__in=mock.GRUPY_GOSCI, is_superuser=False, is_active=True)
            .select_related("osoba").prefetch_related("groups", "osoba__przydzialy").distinct())


def _z_konta(user) -> mock.Osoba:
    osoba = getattr(user, "osoba", None)  # konto dodane w panelu admina może nie mieć wpisu Osoba
    return mock.Osoba(
        id=user.pk,
        nazwa=user.first_name or user.get_username(),
        grupa=next(g.name for g in user.groups.all() if g.name in mock.GRUPY_GOSCI),
        moduly_dodatkowe=frozenset(p.modul for p in osoba.przydzialy.all()) if osoba else frozenset(),
        wazne_do=osoba.wazne_do if osoba else None,
        login=user.get_username(),
        ma_haslo=user.has_usable_password(),
    )


def wszystkie() -> list[mock.Osoba]:
    if not settings.NF_BAZA:
        return mock.get_osoby_z_dostepem()
    kolejnosc = list(mock.GRUPY_GOSCI)
    return sorted((_z_konta(u) for u in _konta()), key=lambda o: (kolejnosc.index(o.grupa), o.nazwa.lower()))


def znajdz(id: int) -> mock.Osoba | None:
    return next((o for o in wszystkie() if o.id == id), None)


def uzytkownik(id: int):
    """Konto gościa o tym id (nigdy właściciela) albo None."""
    return _konta().filter(pk=id).first()


def dla_uzytkownika(user) -> mock.Osoba | None:
    """Osoba dla zalogowanego konta; None, gdy konto nie jest w żadnej grupie gości."""
    konto = uzytkownik(user.pk)
    return _z_konta(konto) if konto else None


# ------------------------------------------------------------------ zapis (tylko z bazą)

def login_z_nazwy(nazwa: str) -> str:
    """„Paweł K.” -> „pawel-k” (slugify sam gubi „ł”)."""
    return slugify(nazwa.replace("ł", "l").replace("Ł", "L"))


def blad_loginu(login: str) -> str:
    """Opis problemu z loginem albo pusty tekst."""
    User = get_user_model()
    if not login:
        return "Nie umiem utworzyć loginu z tej nazwy. Wpisz go."
    try:
        User.username_validator(login)
    except ValidationError:
        return "Login może mieć tylko litery, cyfry i znaki @ . + - _"
    if User.objects.filter(username__iexact=login).exists():
        return f"Login „{login}” jest już zajęty. Wpisz inny."
    return ""


def _zapisz_przydzialy(osoba: Osoba, moduly) -> None:
    from .dostep import DO_PRZYZNANIA

    osoba.przydzialy.all().delete()
    Przydzial.objects.bulk_create(Przydzial(osoba=osoba, modul=m) for m in sorted(set(moduly) & DO_PRZYZNANIA))


@transaction.atomic
def dodaj(nazwa: str, grupa: str, login: str = "", moduly=(), wazne_do: date | None = None):
    """Tworzy konto bez hasła (nie da się na nie zalogować, dopóki właściciel go nie ustawi)."""
    if grupa not in mock.GRUPY_GOSCI:
        raise ValueError(f"Nieznana grupa: {grupa}")
    user = get_user_model().objects.create_user(username=login or login_z_nazwy(nazwa), first_name=nazwa)
    user.groups.add(Group.objects.get(name=grupa))
    _zapisz_przydzialy(Osoba.objects.create(user=user, wazne_do=wazne_do), moduly)
    return user


@transaction.atomic
def zapisz_dostep(id: int, moduly, wazne_do: date | None) -> None:
    osoba, _ = Osoba.objects.update_or_create(user=uzytkownik(id), defaults={"wazne_do": wazne_do})
    _zapisz_przydzialy(osoba, moduly)


def usun(id: int) -> None:
    """Usuwa konto razem z przydziałami. Otwarte sesje tej osoby przestają działać."""
    uzytkownik(id).delete()


# ------------------------------------------------------------------ logowanie (tylko z bazą)

def _login_konta(login: str) -> str:
    """Login zapisany w bazie: bez rozróżniania wielkości liter, także po e-mailu.
    Nieznany login wraca małymi literami, żeby próby liczyły się razem."""
    User = get_user_model()
    pasujace = list(User.objects.filter(username__iexact=login)[:2])
    if not pasujace and "@" in login:
        pasujace = list(User.objects.filter(email__iexact=login)[:2])
    return pasujace[0].get_username() if len(pasujace) == 1 else login.lower()


def uwierzytelnij(request, login: str, haslo: str):
    """Konto przy zgodnym loginie i haśle, inaczej None (także przy blokadzie po zbyt wielu próbach)."""
    return authenticate(request, username=_login_konta(login), password=haslo)


def zablokowany(request, login: str) -> bool:
    from axes.handlers.proxy import AxesProxyHandler

    return not AxesProxyHandler.is_allowed(request, {"username": _login_konta(login)})


def odpowiedz_blokady(request, odpowiedz, *args, **kwargs):
    """AXES_LOCKOUT_CALLABLE: zostaje zwykły formularz logowania, komunikat dodaje już widok."""
    return odpowiedz
