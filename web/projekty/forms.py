from decimal import Decimal

from django import forms
from django.utils import timezone

from wspolne.forms import DateInput, NFForm

ZAPACHY = [("octowy", "octowy / kwaśny (normalny)"), ("neutralny", "neutralny"), ("dziwny", "dziwny, zgniły")]
WYGLADY = [("nowy_scoby", "nowa warstwa SCOBY"), ("osad", "brązowy osad, nitki (normalne)"),
           ("plesn", "puszyste plamy (pleśń)")]
SMAKI = [("", "— nie próbowano —"), ("za_slodka", "za słodka"), ("ok", "w sam raz"), ("za_kwasna", "za kwaśna")]


class SprawdzenieForm(NFForm):
    wszystko_jest = forms.TypedChoiceField(
        label="Wszystko jest?", choices=[("tak", "tak"), ("nie", "nie, trzeba dokupić")],
        widget=forms.RadioSelect, coerce=str)


class DokupForm(NFForm):
    pozycje = forms.MultipleChoiceField(label="Dodaj do listy zakupów", widget=forms.CheckboxSelectMultiple)

    def __init__(self, *args, brakujace=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["pozycje"].choices = [(n, n) for n in brakujace]


class MycieForm(NFForm):
    sloik = forms.BooleanField(label="Słoik wyparzony", required=True)
    lyzki = forms.BooleanField(label="Łyżki i lejek umyte", required=True)
    butelki = forms.BooleanField(label="Butelki umyte i wyparzone", required=True)


class NastawienieForm(NFForm):
    data = forms.DateField(label="Data nastawienia (dzień 0)", widget=DateInput())
    herbata = forms.CharField(label="Herbata", max_length=100)
    cukier_g = forms.IntegerField(label="Cukier (g)", min_value=20, max_value=300, initial=80)
    objetosc_l = forms.DecimalField(label="Objętość (l)", min_value=Decimal("0.3"), max_value=Decimal("10"),
                                    decimal_places=1, initial=Decimal("1.0"))
    ph_startowe = forms.DecimalField(label="pH płynu startowego", min_value=Decimal("2"), max_value=Decimal("7"),
                                     decimal_places=1, help_text="Musi być ≤ 4,0, inaczej rośnie ryzyko pleśni.")
    temp_c = forms.DecimalField(label="Temperatura otoczenia (°C)", decimal_places=1, min_value=Decimal("5"),
                                max_value=Decimal("40"), initial=Decimal("22"))
    przypomnienie = forms.BooleanField(label="Dodaj przypomnienie w kalendarzu: pomiar od dnia 7", required=False,
                                       initial=True)

    fieldsets = [("Partia", ["data", "herbata", "cukier_g", "objetosc_l"]),
                 ("Warunki", ["ph_startowe", "temp_c", "przypomnienie"])]

    def clean_ph_startowe(self):
        ph = self.cleaned_data["ph_startowe"]
        if ph > Decimal("4.0"):
            raise forms.ValidationError("pH płynu startowego musi być ≤ 4,0. Dodaj więcej płynu startowego.")
        return ph

    def clean_temp_c(self):
        t = self.cleaned_data["temp_c"]
        if not Decimal("18") <= t <= Decimal("30"):
            raise forms.ValidationError("Za zimno lub za ciepło: zalecane ok. 20–25 °C.")
        return t

    def clean_data(self):
        d = self.cleaned_data["data"]
        if d > timezone.localdate():
            raise forms.ValidationError("Data nastawienia nie może być w przyszłości.")
        return d


class PomiarForm(NFForm):
    data = forms.DateField(label="Data pomiaru", widget=DateInput())
    dzien = forms.IntegerField(label="Dzień fermentacji", min_value=0, max_value=30)
    ph = forms.DecimalField(label="pH", min_value=Decimal("1.5"), max_value=Decimal("7"), decimal_places=2)
    temp_c = forms.DecimalField(label="Temperatura (°C)", decimal_places=1, min_value=Decimal("5"),
                                max_value=Decimal("40"))
    zapach = forms.ChoiceField(label="Zapach", choices=ZAPACHY)
    wyglad = forms.ChoiceField(label="Wygląd", choices=WYGLADY)
    smak = forms.ChoiceField(label="Smak", choices=SMAKI, required=False)
    notatka = forms.CharField(label="Notatka", required=False, widget=forms.Textarea(attrs={"rows": 2}),
                              max_length=500)

    fieldsets = [("Pomiar", ["data", "dzien", "ph", "temp_c"]), ("Ocena", ["zapach", "wyglad", "smak", "notatka"])]

    def clean(self):
        dane = super().clean()
        if dane.get("dzien") is not None and dane["dzien"] < 7 and dane.get("smak"):
            self.add_error("smak", "Smak oceniamy od dnia 7.")
        return dane


class RozlanieForm(NFForm):
    data = forms.DateField(label="Data rozlania", widget=DateInput())
    liczba_butelek = forms.IntegerField(label="Liczba butelek", min_value=1, max_value=30)
    dodatki = forms.CharField(label="Dodatki do drugiej fermentacji", required=False, max_length=200,
                              help_text="Np. imbir, owoce, sok.")
    wolne_miejsce = forms.BooleanField(label="Zostawiłem ok. 2,5 cm wolnego miejsca w butelkach", required=True)
    rozcienczona = forms.BooleanField(label="Rozcieńczona świeżą herbatą (była za kwaśna)", required=False)


class DrugaFermentacjaForm(NFForm):
    dni = forms.IntegerField(label="Ile dni w temp. pokojowej", min_value=0, max_value=3, initial=2,
                             help_text="0 = pomijam drugą fermentację.")
    odgazowanie = forms.BooleanField(label="Codziennie odgazowuję butelki", required=False)


class LodowkaForm(NFForm):
    data = forms.DateField(label="Do lodówki od", widget=DateInput())
    spozyc_do = forms.DateField(label="Spożyć do", widget=DateInput(), help_text="Ok. 4 °C, do 30 dni.")

    def clean(self):
        dane = super().clean()
        if dane.get("data") and dane.get("spozyc_do"):
            if dane["spozyc_do"] < dane["data"]:
                self.add_error("spozyc_do", "Data przed włożeniem do lodówki.")
            elif (dane["spozyc_do"] - dane["data"]).days > 30:
                self.add_error("spozyc_do", "Najwyżej 30 dni w lodówce.")
        return dane


class ScobyForm(NFForm):
    data = forms.DateField(label="Data odłożenia", widget=DateInput())
    plyn_procent = forms.IntegerField(label="Ile płynu z SCOBY (%)", min_value=10, max_value=50, initial=20)
    kolejna_porcja = forms.BooleanField(label="Zaplanuj kolejną porcję (cykl co 1–2 tygodnie)", required=False,
                                        initial=True)


class WylejForm(NFForm):
    powod = forms.CharField(label="Co poszło nie tak?", widget=forms.Textarea(attrs={"rows": 3}), max_length=500)
    wyparzone = forms.BooleanField(label="Słoik wyparzony", required=True)
