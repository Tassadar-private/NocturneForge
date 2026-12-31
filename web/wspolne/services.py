"""Dane wspólne modułów: kategorie, kontakty i lokalizacje.

Z bazą (settings.NF_BAZA): modele z models.py. Bez bazy: przykładowe dane z mock.py (tylko odczyt).
Te same nazwy i kształt danych co w mock.py. Moduł przechodzi na te funkcje dopiero wtedy, gdy jego własne
dane są w bazie: przykładowe dane z mock.py wskazują numery przykładowych kontaktów i miejsc, nie prawdziwych.
"""

from __future__ import annotations

from django.conf import settings

from . import mock
from .models import Kategoria, Kontakt, Lokalizacja


def _po_id(elementy, id: int):
    return next((e for e in elementy if e.id == id), None)


def get_contacts(rola: str | None = None) -> list:
    if not settings.NF_BAZA:
        return mock.get_contacts(rola)
    kontakty = Kontakt.objects.all()
    return list(kontakty.filter(rola=rola) if rola else kontakty)


def get_contact(id: int):
    return _po_id(get_contacts(), id)


def get_locations() -> list:
    """Płaska lista z rodzic_id (drzewo buduje utils.buduj_drzewo)."""
    return list(Lokalizacja.objects.all()) if settings.NF_BAZA else mock.get_locations()


def get_location(id: int):
    return _po_id(get_locations(), id)


def sciezki_lokalizacji(miejsca=None) -> list[tuple[int, str]]:
    """(id, „Mieszkanie › Kuchnia › Spiżarnia”) dla wszystkich miejsc, alfabetycznie. Jedno zapytanie."""
    po_id = {m.id: m for m in (get_locations() if miejsca is None else miejsca)}

    def sciezka(m) -> str:
        return f"{sciezka(po_id[m.rodzic_id])} › {m.nazwa}" if m.rodzic_id else m.nazwa

    return sorted(((m.id, sciezka(m)) for m in po_id.values()), key=lambda w: w[1].lower())


def get_categories(modul: str) -> list:
    if not settings.NF_BAZA:
        return mock.get_categories(modul)
    return list(Kategoria.objects.filter(modul=modul))
