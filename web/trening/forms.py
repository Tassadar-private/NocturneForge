import re
from decimal import Decimal

from django import forms
from django.utils import timezone

from wspolne.forms import DateInput, NFForm, TimeInput

from .mock import DNI, TYPY

CELE = [("sila", "siła"), ("kondycja", "kondycja"), ("sylwetka", "sylwetka")]
TYPY_TRENINGU = [(k, v) for k, v in TYPY.items() if k != "wolne"]


class CelForm(NFForm):
    typ = forms.ChoiceField(label="Cel główny", choices=CELE, widget=forms.RadioSelect)
    opis = forms.CharField(label="Opis celu", max_length=200)
    termin = forms.DateField(label="Termin", widget=DateInput())
    treningi_w_tygodniu = forms.IntegerField(label="Treningów w tygodniu", min_value=1, max_value=14)
    kcal = forms.IntegerField(label="Kalorie dziennie (kcal)", min_value=1000, max_value=6000)
    bialko_g = forms.IntegerField(label="Białko (g)", min_value=0, max_value=400)
    tluszcz_g = forms.IntegerField(label="Tłuszcz (g)", min_value=0, max_value=300)
    wegle_g = forms.IntegerField(label="Węglowodany (g)", min_value=0, max_value=800)

    fieldsets = [("Cel", ["typ", "opis", "termin", "treningi_w_tygodniu"]),
                 ("Cele makro (trafią do suwaków w Jedzeniu)", ["kcal", "bialko_g", "tluszcz_g", "wegle_g"])]

    def clean_termin(self):
        t = self.cleaned_data["termin"]
        if t <= timezone.localdate():
            raise forms.ValidationError("Termin celu musi być w przyszłości.")
        return t

    def clean(self):
        d = super().clean()
        if all(d.get(k) is not None for k in ("kcal", "bialko_g", "tluszcz_g", "wegle_g")):
            z_makro = d["bialko_g"] * 4 + d["wegle_g"] * 4 + d["tluszcz_g"] * 9
            if abs(z_makro - d["kcal"]) > d["kcal"] * 0.1:
                raise forms.ValidationError(
                    f"Makro daje {z_makro} kcal, a podano {d['kcal']} kcal (różnica ponad 10%).")
        return d


class RegeneracjaForm(NFForm):
    data = forms.DateField(label="Data", widget=DateInput())
    sen_h = forms.DecimalField(label="Sen (godziny)", min_value=Decimal("0"), max_value=Decimal("16"), decimal_places=1)
    jakosc_snu = forms.TypedChoiceField(label="Jakość snu", coerce=int, choices=[(i, str(i)) for i in range(1, 6)],
                                        widget=forms.RadioSelect)
    dzien_wolny = forms.BooleanField(label="Dzień wolny od treningu", required=False)
    zakwasy = forms.TypedChoiceField(label="Zakwasy", coerce=int,
                                     choices=[(0, "brak"), (1, "lekkie"), (2, "średnie"), (3, "mocne")])


class LogForm(NFForm):
    data = forms.DateField(label="Data", widget=DateInput())
    typ = forms.ChoiceField(label="Rodzaj", choices=TYPY_TRENINGU)
    czas_min = forms.IntegerField(label="Czas (min)", min_value=1, max_value=600)
    cwiczenia = forms.CharField(
        label="Ćwiczenia", widget=forms.Textarea(attrs={"rows": 5}),
        help_text="Jedno w linii: nazwa; serie x powtórzenia; ciężar kg. Np. „Przysiad; 5x5; 80”. "
                  "Ciężar opcjonalny.")
    samopoczucie = forms.TypedChoiceField(label="Samopoczucie", coerce=int,
                                          choices=[(i, str(i)) for i in range(1, 6)], widget=forms.RadioSelect)
    notatka = forms.CharField(label="Notatka", required=False, widget=forms.Textarea(attrs={"rows": 2}),
                              max_length=500)

    fieldsets = [("Trening", ["data", "typ", "czas_min"]), ("Ćwiczenia, serie, ciężar", ["cwiczenia"]),
                 ("Po treningu", ["samopoczucie", "notatka"])]

    WZOR = re.compile(r"^\s*(?P<nazwa>[^;]+?)\s*;\s*(?P<serie>\d+)\s*[x×]\s*(?P<powt>\d+)\s*(?:;\s*(?P<kg>\d+(?:[.,]\d+)?)\s*(?:kg)?)?\s*$",
                      re.I)

    def clean_data(self):
        d = self.cleaned_data["data"]
        if d > timezone.localdate():
            raise forms.ValidationError("Nie można zapisać treningu z przyszłości.")
        return d

    def clean_cwiczenia(self):
        linie = [l for l in self.cleaned_data["cwiczenia"].splitlines() if l.strip()]
        bledy, wynik = [], []
        for nr, linia in enumerate(linie, 1):
            m = self.WZOR.match(linia)
            if not m:
                bledy.append(f"linia {nr}: „{linia.strip()}”")
                continue
            kg = m.group("kg")
            wynik.append(f"{m.group('nazwa')}: {m.group('serie')}×{m.group('powt')}" + (f" @ {kg} kg" if kg else ""))
        if bledy:
            raise forms.ValidationError("Nie rozpoznano formatu: " + "; ".join(bledy) + ". Użyj „nazwa; 5x5; 80”.")
        return wynik


class PomiarForm(NFForm):
    data = forms.DateField(label="Data", widget=DateInput())
    waga_kg = forms.DecimalField(label="Waga (kg)", min_value=Decimal("30"), max_value=Decimal("250"), decimal_places=1)
    obwod_pasa_cm = forms.DecimalField(label="Obwód pasa (cm)", min_value=Decimal("40"), max_value=Decimal("200"),
                                       decimal_places=1)
    tetno_spoczynkowe = forms.IntegerField(label="Tętno spoczynkowe", min_value=30, max_value=120)
    przysiad_1rm_kg = forms.DecimalField(label="Przysiad 1RM (kg)", required=False, min_value=Decimal("0"),
                                         max_value=Decimal("400"), decimal_places=1)
    bieg_5km_min = forms.DecimalField(label="Bieg 5 km (min)", required=False, min_value=Decimal("12"),
                                      max_value=Decimal("90"), decimal_places=1)


class ZmianaPlanuForm(NFForm):
    dzien = forms.TypedChoiceField(label="Dzień", coerce=int, choices=list(enumerate(DNI)))
    typ = forms.ChoiceField(label="Rodzaj", choices=list(TYPY.items()))
    nazwa = forms.CharField(label="Nazwa treningu", max_length=100, required=False)
    godzina = forms.TimeField(label="Godzina", widget=TimeInput(), required=False)
    powod = forms.CharField(label="Powód zmiany", widget=forms.Textarea(attrs={"rows": 2}), max_length=300,
                            help_text="Np. postęp za wolny w biegu: dodaję drugi trening cardio.")
    do_kalendarza = forms.BooleanField(label="Zaktualizuj bloki w Kalendarzu", required=False, initial=True)

    def clean(self):
        d = super().clean()
        if d.get("typ") and d["typ"] != "wolne" and not d.get("nazwa"):
            self.add_error("nazwa", "Podaj nazwę treningu.")
        return d
