"""Formularze modułu biblioteka."""

from __future__ import annotations

import re

from django import forms
from django.utils import timezone

from wspolne.forms import NFForm

from . import mock

STATUS_CHOICES = list(mock.STATUSY.items())
PRIORYTET_CHOICES = [(str(k), v) for k, v in mock.PRIORYTETY.items()]


def _wybory(lista, puste="dowolny"):
    return [("", puste)] + [(x, x) for x in lista]


class ZapisMixin(forms.Form):
    """Wspólne pola zapisu: status, priorytet, kto polecił."""

    status = forms.ChoiceField(label="Status", choices=STATUS_CHOICES, initial="chce")
    priorytet = forms.TypedChoiceField(label="Priorytet", choices=PRIORYTET_CHOICES, coerce=int, initial="2")
    kto_polecil = forms.CharField(label="Kto polecił", required=False, max_length=80)


def _isbn_ok(isbn: str) -> bool:
    c = re.sub(r"[\s-]", "", isbn).upper()
    if re.fullmatch(r"\d{9}[\dX]", c):
        return sum((10 - i) * (10 if ch == "X" else int(ch)) for i, ch in enumerate(c)) % 11 == 0
    if re.fullmatch(r"\d{13}", c):
        return sum(int(ch) * (1 if i % 2 == 0 else 3) for i, ch in enumerate(c)) % 10 == 0
    return False


class KsiazkaForm(ZapisMixin, NFForm):
    typ = forms.ChoiceField(label="Typ", choices=[("ksiazka", "książka"), ("komiks", "komiks")], widget=forms.RadioSelect,
                            initial="ksiazka")
    isbn = forms.CharField(label="ISBN", max_length=20, required=False, help_text="Dane (okładka, opis) uzupełni backend.")
    tytul = forms.CharField(label="Tytuł", max_length=200)
    autor = forms.CharField(label="Autor", max_length=120)
    seria = forms.CharField(label="Seria", max_length=120, required=False)
    strony = forms.IntegerField(label="Liczba stron", min_value=1, max_value=20000, required=False)

    fieldsets = [
        ("Pozycja", ["typ", "isbn", "tytul", "autor", "seria", "strony"]),
        ("Zapis", ["status", "priorytet", "kto_polecil"]),
    ]

    def clean_isbn(self):
        isbn = self.cleaned_data["isbn"].strip()
        if isbn and not _isbn_ok(isbn):
            raise forms.ValidationError("Nieprawidłowy ISBN (10 lub 13 cyfr z poprawną sumą kontrolną).")
        return re.sub(r"[\s-]", "", isbn)


class FilmForm(ZapisMixin, NFForm):
    tmdb_id = forms.IntegerField(label="ID w TMDB", min_value=1, required=False,
                                 help_text="Dane (obsada, gdzie obejrzeć) uzupełni backend.")
    tytul = forms.CharField(label="Tytuł", max_length=200)
    rok = forms.IntegerField(label="Rok", min_value=1880, required=False)
    dlugosc_min = forms.IntegerField(label="Długość (min)", min_value=1, max_value=1000, required=False)

    fieldsets = [
        ("Film", ["tmdb_id", "tytul", "rok", "dlugosc_min"]),
        ("Zapis", ["status", "priorytet", "kto_polecil"]),
    ]

    def clean_rok(self):
        rok = self.cleaned_data["rok"]
        if rok and rok > timezone.localdate().year + 5:
            raise forms.ValidationError("Rok zbyt odległy.")
        return rok


class SerialForm(ZapisMixin, NFForm):
    tmdb_id = forms.IntegerField(label="ID w TMDB", min_value=1, required=False,
                                 help_text="Sezony i nowe odcinki uzupełni backend.")
    tytul = forms.CharField(label="Tytuł", max_length=200)
    sezony = forms.IntegerField(label="Liczba sezonów", min_value=1, max_value=100, required=False)
    sezon = forms.IntegerField(label="Oglądam sezon", min_value=1, required=False)
    odcinek = forms.IntegerField(label="Odcinek", min_value=1, required=False)
    sledz_nowe = forms.BooleanField(label="Powiadamiaj o nowych odcinkach", required=False, initial=True)

    fieldsets = [
        ("Serial", ["tmdb_id", "tytul", "sezony"]),
        ("Postęp", ["sezon", "odcinek", "sledz_nowe"]),
        ("Zapis", ["status", "priorytet", "kto_polecil"]),
    ]

    def clean(self):
        d = super().clean()
        if d.get("sezony") and d.get("sezon") and d["sezon"] > d["sezony"]:
            self.add_error("sezon", "Sezon większy niż liczba sezonów.")
        return d


class GraForm(ZapisMixin, NFForm):
    igdb_id = forms.IntegerField(label="ID w IGDB", min_value=1, required=False, help_text="Dane gry uzupełni backend.")
    steam_id = forms.IntegerField(label="Steam App ID", min_value=1, required=False,
                                  help_text="Import biblioteki Steam: backend (agent Biblioteka).")
    tytul = forms.CharField(label="Tytuł", max_length=200)
    platformy = forms.MultipleChoiceField(label="Platformy", choices=[(p, p) for p in mock.get_platforms()],
                                          widget=forms.CheckboxSelectMultiple)
    gdzie_posiadam = forms.CharField(label="Gdzie posiadam (Steam, GOG, pudełko…)", max_length=60, required=False)
    tryby = forms.MultipleChoiceField(label="Tryby", required=False, widget=forms.CheckboxSelectMultiple,
                                      choices=[("single", "single"), ("coop", "co-op"), ("multi", "multi")])

    fieldsets = [
        ("Gra", ["igdb_id", "steam_id", "tytul", "platformy", "gdzie_posiadam", "tryby"]),
        ("Zapis", ["status", "priorytet", "kto_polecil"]),
    ]


class PostepForm(NFForm):
    """Postęp — pola zależne od typu (ustawiane w __init__)."""

    status = forms.ChoiceField(label="Status", choices=STATUS_CHOICES)
    ocena = forms.IntegerField(label="Ocena (1–10)", min_value=1, max_value=10, required=False)

    def __init__(self, *args, pozycja=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.pozycja = p = pozycja
        pola = []
        if p.typ in ("ksiazka", "komiks"):
            self.fields["strona"] = forms.IntegerField(label="Strona", min_value=0, max_value=p.strony or 20000, initial=p.strona)
            pola = ["strona"]
        elif p.typ == "serial":
            self.fields["sezon"] = forms.IntegerField(label="Sezon", min_value=1, max_value=p.sezony or 100, initial=p.sezon)
            self.fields["odcinek"] = forms.IntegerField(label="Odcinek", min_value=1, initial=p.odcinek)
            pola = ["sezon", "odcinek"]
        elif p.typ == "gra":
            self.fields["godziny"] = forms.IntegerField(label="Godziny gry", min_value=0, initial=p.godziny)
            self.fields["procent"] = forms.IntegerField(label="Ukończenie (%)", min_value=0, max_value=100, initial=p.procent)
            pola = ["godziny", "procent"]
        self.initial.setdefault("status", p.status)
        self.initial.setdefault("ocena", p.ocena)
        self.fieldsets = [("Postęp", pola + ["status"]), ("Ocena", ["ocena"])] if pola else [("Postęp", ["status", "ocena"])]

    def clean(self):
        d = super().clean()
        if d.get("status") == "ukonczone" and not d.get("ocena"):
            self.add_error("ocena", "Oceń ukończoną pozycję.")
        return d


class SzukajKsiazekForm(forms.Form):
    autor = forms.CharField(label="Autor", required=False)
    gatunek = forms.ChoiceField(label="Gatunek", required=False, choices=_wybory(mock.get_genres("ksiazki")))
    seria = forms.CharField(label="Seria", required=False)
    strony_max = forms.IntegerField(label="Maks. stron", min_value=1, required=False)


class SzukajEkranForm(forms.Form):
    rodzaj = forms.ChoiceField(label="Szukam", choices=[("film", "film"), ("serial", "serial"), ("oba", "oba")],
                               widget=forms.RadioSelect, initial="oba", required=False)
    gatunek = forms.ChoiceField(label="Gatunek", required=False, choices=_wybory(mock.get_genres("filmy")))
    gdzie = forms.ChoiceField(label="Gdzie obejrzeć", required=False, choices=_wybory(mock.get_streaming_services(), "dowolnie"))
    # tylko film
    rok_od = forms.IntegerField(label="Rok od", min_value=1880, required=False)
    dlugosc_max = forms.IntegerField(label="Maks. długość (min)", min_value=1, required=False)
    obsada = forms.CharField(label="Obsada", required=False)
    # tylko serial
    sezony_max = forms.IntegerField(label="Maks. sezonów", min_value=1, required=False)
    zakonczony = forms.ChoiceField(label="Zakończony", required=False,
                                   choices=[("", "obojętnie"), ("tak", "tak"), ("nie", "nie (trwa)")])

    POLA_FILM = ("rok_od", "dlugosc_max", "obsada")
    POLA_SERIAL = ("sezony_max", "zakonczony")


class SzukajGierForm(forms.Form):
    platforma = forms.ChoiceField(label="Platforma", required=False, choices=_wybory(mock.get_platforms(), "dowolna"))
    gatunek = forms.ChoiceField(label="Gatunek", required=False, choices=_wybory(mock.get_genres("gry")))
    czas_max = forms.IntegerField(label="Maks. czas ukończenia (h)", min_value=1, required=False)
    tryb = forms.ChoiceField(label="Tryb", required=False,
                             choices=[("", "dowolny"), ("single", "single"), ("coop", "co-op"), ("multi", "multi")])


class PolecanieForm(forms.Form):
    dla_kogo = forms.CharField(label="Dla kogo", max_length=80)
    kategoria = forms.ChoiceField(label="Co", required=False,
                                  choices=[("", "cokolwiek"), ("ksiazki", "książki"), ("filmy", "filmy i seriale"), ("gry", "gry")])
    gatunek = forms.ChoiceField(label="Gatunek", required=False, choices=_wybory(mock.get_genres()))


class PolecanieGosciaForm(forms.Form):
    """Polecanie dla gościa: bez pola „dla kogo” (gość pyta dla siebie)."""

    kategoria = forms.ChoiceField(label="Co", required=False,
                                  choices=[("", "cokolwiek"), ("ksiazki", "książki"), ("filmy", "filmy i seriale"), ("gry", "gry")])
    gatunek = forms.ChoiceField(label="Gatunek", required=False, choices=_wybory(mock.get_genres()))
