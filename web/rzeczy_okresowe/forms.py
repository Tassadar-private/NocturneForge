"""Formularze rzeczy okresowych."""

from __future__ import annotations

from datetime import time

from django import forms
from django.utils import timezone

from wspolne.forms import DateInput, NFForm, TimeInput

from . import mock

ESKALACJE = [("brak", "brak"), ("codziennie", "codziennie po terminie"), ("co_godzine", "co godzinę w dniu terminu")]
POGODA = [("", "bez warunku"), ("sucho", "sucho przez 3 dni"), ("powyzej_7", "powyżej 7 °C przez tydzień"),
          ("bez_przymrozkow", "bez przymrozków")]
JEDNOSTKI = [("km", "km"), ("mth", "motogodziny"), ("h", "godziny pracy")]


class AkcjaForm(NFForm):
    """Akcja na zadaniu z listy „Dziś i zaległe”: zrobione / przełóż / pomiń."""

    akcja = forms.ChoiceField(label="Akcja", widget=forms.RadioSelect, initial="zrobione",
                              choices=[("zrobione", "zrobione"), ("przeloz", "przełóż"), ("pomin", "pomiń")])
    nowa_data = forms.DateField(label="Nowa data", required=False, widget=DateInput(),
                                help_text="Tylko przy „przełóż”.")
    notatka = forms.CharField(label="Notatka", required=False, max_length=300)

    def clean(self):
        d = super().clean()
        if d.get("akcja") == "przeloz":
            nd = d.get("nowa_data")
            if not nd:
                self.add_error("nowa_data", "Podaj nową datę.")
            elif nd <= timezone.localdate():
                self.add_error("nowa_data", "Nowa data musi być w przyszłości.")
        return d


class ZadanieBazaForm(NFForm):
    """Część wspólna dodawania: nazwa, przypomnienia, powiązania. Pola reguły dodaje podklasa rodzaju."""

    rodzaj = ""
    pola_reguly: list[str] = []

    nazwa = forms.CharField(label="Nazwa", max_length=200)
    dni_wczesniej = forms.IntegerField(label="Przypomnij (dni wcześniej)", min_value=0, max_value=365, initial=3)
    eskalacja = forms.ChoiceField(label="Eskalacja", choices=ESKALACJE, initial="brak")
    przedmiot = forms.CharField(label="Powiązany przedmiot", required=False, max_length=200)
    osoba = forms.TypedChoiceField(label="Powiązana osoba", required=False, coerce=int, empty_value=None)
    koszt = forms.DecimalField(label="Koszt jednorazowy (zł)", required=False, min_value=0, max_digits=10, decimal_places=2)
    do_kalendarza = forms.BooleanField(label="Dodaj terminy do kalendarza", required=False, initial=True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # TODO(backend): osoby z rzeczy_okresowe.mock.get_people()
        self.fields["osoba"].choices = [("", "— brak —")] + mock.get_people()
        self.fieldsets = [
            ("Zadanie", ["nazwa"]),
            (f"Reguła: {mock.RODZAJE[self.rodzaj][0]}", self.pola_reguly),
            ("Przypomnienia", ["dni_wczesniej", "eskalacja"]),
            ("Powiązania", ["przedmiot", "osoba", "koszt", "do_kalendarza"]),
        ]


class StalyForm(ZadanieBazaForm):
    rodzaj = "staly"
    pola_reguly = ["dzien_miesiaca", "co_ile_miesiecy"]
    dzien_miesiaca = forms.IntegerField(label="Dzień miesiąca", min_value=1, max_value=31, initial=10)
    co_ile_miesiecy = forms.IntegerField(label="Co ile miesięcy", min_value=1, max_value=24, initial=1)


class OdstepForm(ZadanieBazaForm):
    rodzaj = "odstep"
    pola_reguly = ["odstep_dni", "ostatnie_wykonanie"]
    odstep_dni = forms.IntegerField(label="Odstęp (dni od ostatniego wykonania)", min_value=1, max_value=3650, initial=90)
    ostatnie_wykonanie = forms.DateField(label="Ostatnio wykonane", required=False, widget=DateInput())

    def clean_ostatnie_wykonanie(self):
        d = self.cleaned_data.get("ostatnie_wykonanie")
        if d and d > timezone.localdate():
            raise forms.ValidationError("Data ostatniego wykonania nie może być w przyszłości.")
        return d


class LicznikForm(ZadanieBazaForm):
    rodzaj = "licznik"
    pola_reguly = ["co_ile", "jednostka", "stan_obecny"]
    co_ile = forms.IntegerField(label="Co ile", min_value=1, initial=15000)
    jednostka = forms.ChoiceField(label="Jednostka", choices=JEDNOSTKI)
    stan_obecny = forms.IntegerField(label="Stan obecny licznika", min_value=0)


class WaznoscForm(ZadanieBazaForm):
    rodzaj = "waznosc"
    pola_reguly = ["data_wygasniecia"]
    data_wygasniecia = forms.DateField(label="Data wygaśnięcia", widget=DateInput())

    def clean_data_wygasniecia(self):
        d = self.cleaned_data["data_wygasniecia"]
        if d <= timezone.localdate():
            raise forms.ValidationError("Data wygaśnięcia musi być w przyszłości.")
        return d


class SezonForm(ZadanieBazaForm):
    rodzaj = "sezon"
    pola_reguly = ["okno_od", "okno_do", "warunek_pogody"]
    okno_od = forms.DateField(label="Okno od", widget=DateInput())
    okno_do = forms.DateField(label="Okno do", widget=DateInput())
    warunek_pogody = forms.ChoiceField(label="Warunek pogody (opcjonalnie)", choices=POGODA, required=False)

    def clean(self):
        d = super().clean()
        if d.get("okno_od") and d.get("okno_do") and d["okno_do"] < d["okno_od"]:
            self.add_error("okno_do", "Koniec okna przed początkiem.")
        return d


class ZapasForm(ZadanieBazaForm):
    rodzaj = "zapas"
    pola_reguly = ["przedmiot_magazyn", "zuzycie_dzienne", "prog_dni"]
    przedmiot_magazyn = forms.TypedChoiceField(label="Przedmiot z magazynu", coerce=int)
    zuzycie_dzienne = forms.DecimalField(label="Zużycie dzienne (szt. / g)", min_value=0.01, max_digits=8, decimal_places=2)
    prog_dni = forms.IntegerField(label="Alarm, gdy zapasu na mniej niż (dni)", min_value=1, max_value=90, initial=7)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # TODO(backend): przedmioty z magazynu — rzeczy_okresowe.mock.get_stock_items()
        self.fields["przedmiot_magazyn"].choices = mock.get_stock_items()


FORMULARZE = {
    "staly": StalyForm,
    "odstep": OdstepForm,
    "licznik": LicznikForm,
    "waznosc": WaznoscForm,
    "sezon": SezonForm,
    "zapas": ZapasForm,
}


class DawkaForm(NFForm):
    """Potwierdzenie dawki: przyjęte (zapas −1) / później (ponowne przypomnienie)."""

    decyzja = forms.ChoiceField(label="Dawka", widget=forms.RadioSelect, initial="przyjete",
                                choices=[("przyjete", "przyjęta"), ("pozniej", "przypomnij później")])
    godzina = forms.TimeField(label="Godzina dawki", widget=TimeInput())
    za_ile_min = forms.TypedChoiceField(label="Przypomnij za", coerce=int, required=False, initial=30,
                                        choices=[(15, "15 min"), (30, "30 min"), (60, "1 h")])


class NawykForm(NFForm):
    nazwa = forms.CharField(label="Nawyk", max_length=120)
    cel_tygodniowy = forms.IntegerField(label="Cel tygodniowy (razy)", min_value=1, max_value=7, initial=3)


class SzablonDataForm(NFForm):
    data = forms.DateField(label="Data wyjazdu lub wydarzenia", widget=DateInput())


class KosztyForm(NFForm):
    rok = forms.IntegerField(label="Rok", min_value=2020, max_value=2100)


def godzina_z_tekstu(tekst: str | None) -> time | None:
    try:
        h, m = (int(x) for x in (tekst or "").split(":")[:2])
        return time(h, m)
    except ValueError:
        return None
