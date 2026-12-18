"""Formularze modułu Elektronika."""

from __future__ import annotations

import re

from django import forms
from django.utils import timezone

from magazyn import mock as magazyn_mock
from wspolne.forms import DateInput, NFForm

from . import mock

# Konfiguracja to notatka jawna: blokujemy oczywiste sekrety (UI nie przechowuje haseł).
_SEKRET = re.compile(r"(has[łl]o|password|passwd|pin|klucz\s*wifi|psk)\s*[:=]", re.IGNORECASE)


class UrzadzenieForm(NFForm):
    nazwa = forms.CharField(label="Nazwa", max_length=120)
    typ = forms.ChoiceField(label="Typ", choices=list(mock.TYPY.items()))
    model = forms.CharField(label="Model", max_length=120)
    nr_seryjny = forms.CharField(label="Numer seryjny", required=False, max_length=100)
    data_zakupu = forms.DateField(label="Data zakupu", required=False, widget=DateInput())
    specyfikacja = forms.CharField(
        label="Specyfikacja", required=False, widget=forms.Textarea(attrs={"rows": 4}),
        help_text="Jedna cecha w linii: „Nazwa: wartość”, np. „RAM: 32 GB”.")
    konfiguracja = forms.CharField(
        label="Konfiguracja", required=False, max_length=2000, widget=forms.Textarea(attrs={"rows": 3}),
        help_text="Hostname, IP, system. Bez haseł — te trzymaj w menedżerze haseł.")
    przedmiot = forms.TypedChoiceField(label="Przedmiot w magazynie (gwarancja, paragon)", coerce=int,
                                       required=False, empty_value=None)

    fieldsets = [
        ("Urządzenie", ["nazwa", "typ", "model", "nr_seryjny", "data_zakupu"]),
        ("Specyfikacja i konfiguracja", ["specyfikacja", "konfiguracja"]),
        ("Magazyn", ["przedmiot"]),
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # TODO(backend): przedmioty z magazyn.mock.get_items()
        self.fields["przedmiot"].choices = [("", "— brak —")] + [(p.id, p.nazwa) for p in magazyn_mock.get_items()]

    def clean_specyfikacja(self):
        tekst = self.cleaned_data.get("specyfikacja", "")
        spec = {}
        for nr, linia in enumerate(tekst.splitlines(), 1):
            if not linia.strip():
                continue
            if ":" not in linia:
                raise forms.ValidationError(f"Linia {nr}: brak dwukropka (format „Nazwa: wartość”).")
            k, v = linia.split(":", 1)
            spec[k.strip()] = v.strip()
        return spec

    def clean_konfiguracja(self):
        tekst = self.cleaned_data.get("konfiguracja", "")
        if _SEKRET.search(tekst):
            raise forms.ValidationError("Nie zapisuj haseł ani kluczy w konfiguracji.")
        return tekst

    def clean_data_zakupu(self):
        d = self.cleaned_data.get("data_zakupu")
        if d and d > timezone.localdate():
            raise forms.ValidationError("Data zakupu nie może być w przyszłości.")
        return d


class SerwisForm(NFForm):
    rodzaj = forms.ChoiceField(label="Rodzaj", choices=list(mock.RODZAJE_SERWISU.items()))
    opis = forms.CharField(label="Co zrobić", max_length=200)
    powtarzaj = forms.BooleanField(label="Powtarzaj (zadanie w Rzeczach okresowych)", required=False, initial=True)
    co_ile_dni = forms.IntegerField(label="Co ile dni", required=False, min_value=1, max_value=3650)
    ostatnio = forms.DateField(label="Ostatnio zrobione", required=False, widget=DateInput())

    def clean(self):
        dane = super().clean()
        if dane.get("powtarzaj") and not dane.get("co_ile_dni"):
            self.add_error("co_ile_dni", "Podaj, co ile dni powtarzać.")
        if dane.get("ostatnio") and dane["ostatnio"] > timezone.localdate():
            self.add_error("ostatnio", "Data nie może być w przyszłości.")
        return dane


class WykonanoForm(NFForm):
    data = forms.DateField(label="Wykonano dnia", widget=DateInput())
    notatka = forms.CharField(label="Notatka", required=False, max_length=500)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["data"].initial = timezone.localdate()

    def clean_data(self):
        d = self.cleaned_data["data"]
        if d > timezone.localdate():
            raise forms.ValidationError("Data nie może być w przyszłości.")
        return d


class ProjektDIYForm(NFForm):
    nazwa = forms.CharField(label="Nazwa", max_length=120)
    opis = forms.CharField(label="Opis", required=False, max_length=2000, widget=forms.Textarea(attrs={"rows": 3}))
    status = forms.ChoiceField(label="Status", choices=list(mock.STATUSY_DIY.items()), initial="pomysl")
    czesci = forms.CharField(label="Części", required=False, widget=forms.Textarea(attrs={"rows": 3}),
                             help_text="Jedna w linii; „+” na początku = już mam.")
    budzet = forms.DecimalField(label="Budżet (zł)", required=False, min_value=0, max_digits=10, decimal_places=2)
    do_projektow = forms.BooleanField(label="Utwórz też projekt w module Projekty", required=False)

    def clean_czesci(self):
        wynik = []
        for linia in self.cleaned_data.get("czesci", "").splitlines():
            linia = linia.strip()
            if linia:
                mam = linia.startswith("+")
                wynik.append((linia.lstrip("+").strip(), mam))
        return wynik


class WishlistForm(NFForm):
    nazwa = forms.CharField(label="Nazwa", max_length=200)
    priorytet = forms.ChoiceField(label="Priorytet", choices=list(mock.PRIORYTETY.items()), initial="sredni")
    cena_docelowa = forms.DecimalField(label="Cena docelowa (zł)", required=False, min_value=0, max_digits=10,
                                       decimal_places=2, help_text="Powiadomię, gdy któraś oferta spadnie poniżej.")
    linki = forms.CharField(label="Linki do ofert", required=False, widget=forms.Textarea(attrs={"rows": 3}),
                            help_text="Jeden link w linii; backend będzie sprawdzał ceny.")
    notatka = forms.CharField(label="Notatka", required=False, max_length=500)
    moze_byc_prezentem = forms.BooleanField(label="Może być prezentem", required=False,
                                            help_text="Pozycja pojawi się na liście życzeń w Prezentach.")

    def clean_linki(self):
        walidator = forms.URLField()
        linki = [l.strip() for l in self.cleaned_data.get("linki", "").splitlines() if l.strip()]
        for l in linki:
            try:
                walidator.clean(l)
            except forms.ValidationError:
                raise forms.ValidationError(f"Niepoprawny link: {l}")
        return linki
