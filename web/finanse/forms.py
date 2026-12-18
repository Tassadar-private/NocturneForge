"""Formularze modułu finanse."""

from __future__ import annotations

from datetime import timedelta

from django import forms
from django.utils import timezone

from wspolne.forms import DateInput, NFForm

from . import mock


def _kwota(label, required=True):
    return forms.DecimalField(label=label, required=required, min_value=0, max_digits=12, decimal_places=2)


class TransakcjaForm(NFForm):
    typ = forms.ChoiceField(label="Typ", choices=list(mock.TYPY.items()), initial="zmienny")
    kwota = forms.DecimalField(label="Kwota (zł)", min_value=0.01, max_digits=12, decimal_places=2)
    data = forms.DateField(label="Data", widget=DateInput())
    kategoria = forms.ChoiceField(label="Kategoria")
    zrodlo = forms.ChoiceField(label="Źródło", choices=list(mock.ZRODLA.items()), initial="reczne")
    opis = forms.CharField(label="Opis", max_length=200, required=False)
    paragon = forms.FileField(label="Paragon / faktura", required=False)

    fieldsets = [("Transakcja", ["typ", "kwota", "data", "kategoria"]), ("Szczegóły", ["zrodlo", "opis", "paragon"])]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # TODO(backend): kategorie — finanse.mock.get_categories()
        kategorie = mock.get_categories() + ["Wynagrodzenie", "Najem", "Oszczędności", "Inne"]
        self.fields["kategoria"].choices = [(k, k) for k in kategorie]
        self.fields["data"].initial = timezone.localdate()

    def clean(self):
        d = super().clean()
        if d.get("typ") == "przychod" and d.get("kategoria") in ("Jedzenie", "Transport", "Rozrywka", "Subskrypcje"):
            self.add_error("kategoria", "Ta kategoria dotyczy wydatków, nie przychodów.")
        if d.get("data") and d["data"] > timezone.localdate() + timedelta(days=366):
            self.add_error("data", "Data za daleko w przyszłości.")
        return d

    def clean_paragon(self):
        f = self.cleaned_data.get("paragon")
        if f and not f.name.lower().endswith((".pdf", ".jpg", ".jpeg", ".png")):
            raise forms.ValidationError("Dozwolone: PDF, JPG, PNG.")
        return f


class BudzetForm(NFForm):
    """Plan budżetu na miesiąc: jedno pole kwoty na kategorię."""

    miesiac = forms.CharField(widget=forms.HiddenInput)

    def __init__(self, *args, budzet=(), **kwargs):
        super().__init__(*args, **kwargs)
        for b in budzet:
            self.fields[f"plan_{b.kategoria}"] = _kwota(b.kategoria)
            self.fields[f"plan_{b.kategoria}"].initial = b.plan

    def clean_miesiac(self):
        m = self.cleaned_data["miesiac"]
        if mock.miesiac_klucz(m) != m:
            raise forms.ValidationError("Niepoprawny miesiąc.")
        return m


class SubskrypcjaForm(NFForm):
    nazwa = forms.CharField(label="Nazwa", max_length=100)
    kwota = _kwota("Kwota")
    okres = forms.ChoiceField(label="Okres", choices=[("mies.", "co miesiąc"), ("rok", "co rok")])
    nastepna = forms.DateField(label="Następna płatność", widget=DateInput())
    kategoria = forms.ChoiceField(label="Kategoria")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["kategoria"].choices = [(k, k) for k in mock.get_categories() + ["Praca"]]


class BudzetVPSForm(NFForm):
    budzet = _kwota("Miesięczny budżet VPS (zł)")
    prog_procent = forms.IntegerField(label="Alert przy (% budżetu)", min_value=50, max_value=150, initial=90)


class CelOszczednosciowyForm(NFForm):
    nazwa = forms.CharField(label="Cel", max_length=100)
    cel = forms.DecimalField(label="Kwota docelowa", min_value=1, max_digits=12, decimal_places=2)
    zebrane = _kwota("Już zebrane", required=False)
    miesiecznie = _kwota("Odkładam miesięcznie", required=False)
    termin = forms.DateField(label="Termin", required=False, widget=DateInput())

    def clean(self):
        d = super().clean()
        if d.get("cel") and d.get("zebrane") and d["zebrane"] > d["cel"]:
            self.add_error("zebrane", "Zebrane większe niż kwota docelowa.")
        if d.get("termin") and d["termin"] <= timezone.localdate():
            self.add_error("termin", "Termin musi być w przyszłości.")
        return d
