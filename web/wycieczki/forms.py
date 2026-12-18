import re
from decimal import Decimal

from django import forms
from django.utils import timezone

from wspolne.forms import DateInput, MultipleFileField, NFForm, TimeInput

from . import mock

SEZONY = [("wiosna", "wiosna"), ("lato", "lato"), ("jesień", "jesień"), ("zima", "zima")]
ZDJECIA = (".jpg", ".jpeg", ".png", ".heic", ".webp")
PLACE_ID = re.compile(r"^[A-Za-z0-9_\-]{10,300}$")


def _sprawdz_zdjecia(pliki):
    for p in pliki or []:
        if not p.name.lower().endswith(ZDJECIA):
            raise forms.ValidationError(f"To nie jest zdjęcie: {p.name} (JPG, PNG, HEIC, WEBP).")
        if p.size > 15 * 1024 * 1024:
            raise forms.ValidationError(f"Zdjęcie {p.name} jest większe niż 15 MB.")
    return pliki


def _skala_choices():
    return [(n, f"{n} — {opis}") for n, opis in mock.get_rating_scale().items()]


class PomyslForm(NFForm):
    nazwa = forms.CharField(label="Nazwa wyjazdu", max_length=120)
    miasto = forms.CharField(label="Gdzie", max_length=120)
    z_kim = forms.CharField(label="Z kim", max_length=120, required=False)
    notatki = forms.CharField(label="Pomysły", required=False, widget=forms.Textarea(attrs={"rows": 3}), max_length=2000)


class PlanowanieForm(NFForm):
    od = forms.DateField(label="Od", widget=DateInput())
    do = forms.DateField(label="Do", widget=DateInput())
    budzet = forms.DecimalField(label="Budżet (zł)", min_value=Decimal("0"), max_digits=10, decimal_places=2)
    transport = forms.CharField(label="Transport: bilety, dojazd", max_length=300, required=False)
    nocleg = forms.CharField(label="Nocleg: rezerwacja, adres", max_length=300, required=False)
    do_kalendarza = forms.BooleanField(label="Dodaj do Kalendarza jako wydarzenie kilkudniowe", required=False,
                                       initial=True)
    budzet_do_finansow = forms.BooleanField(label="Zarezerwuj budżet w Finansach", required=False, initial=True)

    fieldsets = [("Termin", ["od", "do", "do_kalendarza"]), ("Budżet", ["budzet", "budzet_do_finansow"]),
                 ("Logistyka", ["transport", "nocleg"])]

    def clean(self):
        d = super().clean()
        if d.get("od") and d.get("do") and d["do"] < d["od"]:
            self.add_error("do", "Koniec wyjazdu przed początkiem.")
        return d


class PunktPlanuForm(NFForm):
    dzien = forms.DateField(label="Dzień", widget=DateInput())
    godzina = forms.TimeField(label="Godzina", widget=TimeInput())
    nazwa = forms.CharField(label="Atrakcja / punkt", max_length=200)
    miejsce = forms.TypedChoiceField(label="Miejsce z bazy ocen", required=False, coerce=int, empty_value=None)

    def __init__(self, *args, wyjazd=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.wyjazd = wyjazd
        self.fields["miejsce"].choices = [("", "—")] + [(m.id, f"{m.nazwa} ({m.miasto})") for m in mock.get_places()]

    def clean_dzien(self):
        d = self.cleaned_data["dzien"]
        w = self.wyjazd
        if w and w.od and w.do and not (w.od <= d <= w.do):
            raise forms.ValidationError(f"Dzień spoza wyjazdu ({w.od:%d.%m.%Y} – {w.do:%d.%m.%Y}).")
        return d


class PakowanieForm(NFForm):
    spakowane = forms.MultipleChoiceField(label="Spakowane", required=False, widget=forms.CheckboxSelectMultiple)

    def __init__(self, *args, pozycje=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["spakowane"].choices = [(p.nazwa, p.nazwa) for p in pozycje]


class OcenaForm(NFForm):
    """Karta oceny: miejsce → kryteria → ocena 1–10 z opisem → wróciłbym? → kontekst."""

    miejsce = forms.TypedChoiceField(label="Miejsce z bazy", required=False, coerce=int, empty_value=None)
    nowe_miejsce = forms.CharField(label="…albo nowe miejsce", max_length=200, required=False)
    miasto = forms.CharField(label="Miasto (dla nowego)", max_length=120, required=False)
    place_id = forms.CharField(label="Google Place ID", max_length=300, required=False,
                               help_text="Opcjonalnie, wklejony identyfikator (bez połączenia z Google).")
    ocena = forms.TypedChoiceField(label="Ocena ogólna", coerce=int, widget=forms.RadioSelect)
    wrocilbym = forms.ChoiceField(label="Wróciłbym?", choices=list(mock.WROCILBYM.items()), widget=forms.RadioSelect)
    data = forms.DateField(label="Data wizyty", widget=DateInput())
    sezon = forms.ChoiceField(label="Sezon", choices=SEZONY)
    z_kim = forms.CharField(label="Z kim", max_length=120, required=False)
    zamowione = forms.CharField(label="Co zamówione", max_length=300, required=False)
    zaplacone = forms.DecimalField(label="Ile zapłacone (zł)", required=False, min_value=Decimal("0"), max_digits=9,
                                   decimal_places=2)
    zdjecie = MultipleFileField(label="Zdjęcie", required=False)
    opis = forms.CharField(label="Uwagi", required=False, widget=forms.Textarea(attrs={"rows": 2}), max_length=1000)

    def __init__(self, *args, typ="restauracja", **kwargs):
        super().__init__(*args, **kwargs)
        self.typ = typ
        self.fields["miejsce"].choices = [("", "— wybierz —")] + [
            (m.id, f"{m.nazwa} ({m.miasto})") for m in mock.get_places(typ)]
        self.fields["ocena"].choices = _skala_choices()
        self.kryteria = mock.get_criteria(typ)
        for klucz, nazwa in self.kryteria:
            self.fields[f"k_{klucz}"] = forms.IntegerField(label=nazwa, min_value=1, max_value=10,
                                                           widget=forms.NumberInput(attrs={"min": 1, "max": 10}))
        if typ != "restauracja":
            del self.fields["zamowione"]
        self.fieldsets = [
            ("Miejsce", ["miejsce", "nowe_miejsce", "miasto", "place_id"]),
            ("Kryteria (1–10)", [f"k_{k}" for k, _ in self.kryteria]),
            ("Karta oceny", ["ocena", "wrocilbym"]),
            ("Kontekst", ["data", "sezon", "z_kim", "zamowione", "zaplacone", "zdjecie", "opis"]),
        ]

    def clean_data(self):
        d = self.cleaned_data["data"]
        if d > timezone.localdate():
            raise forms.ValidationError("Data wizyty nie może być w przyszłości.")
        return d

    def clean_place_id(self):
        p = self.cleaned_data["place_id"].strip()
        if p and not PLACE_ID.match(p):
            raise forms.ValidationError("Nieprawidłowy format Place ID.")
        return p

    def clean_zdjecie(self):
        return _sprawdz_zdjecia(self.cleaned_data.get("zdjecie"))

    def clean(self):
        d = super().clean()
        if not d.get("miejsce") and not d.get("nowe_miejsce"):
            self.add_error("miejsce", "Wybierz miejsce z bazy albo wpisz nowe.")
        if d.get("nowe_miejsce") and not d.get("miasto"):
            self.add_error("miasto", "Podaj miasto nowego miejsca.")
        return d


class PoWyjezdzieForm(NFForm):
    notatki = forms.CharField(label="Notatki", widget=forms.Textarea(attrs={"rows": 4}), max_length=5000)
    zdjecia = MultipleFileField(label="Zdjęcia", required=False)

    def clean_zdjecia(self):
        return _sprawdz_zdjecia(self.cleaned_data.get("zdjecia"))


class RozliczenieForm(NFForm):
    """Faktyczne koszty per kategoria (pola dynamiczne z get_trip_costs)."""

    do_finansow = forms.BooleanField(label="Zapisz jako transakcje w Finansach", required=False, initial=True)

    def __init__(self, *args, koszty=(), **kwargs):
        super().__init__(*args, **kwargs)
        for k in koszty:
            pole = forms.DecimalField(label=f"{k.kategoria} (plan {k.plan} zł)", min_value=Decimal("0"),
                                      max_digits=10, decimal_places=2, required=True)
            pole.initial = k.faktycznie
            self.fields[f"koszt_{k.kategoria.lower()}"] = pole
        self.fields["do_finansow"] = self.fields.pop("do_finansow")


class ZamknijForm(NFForm):
    potwierdzenie = forms.BooleanField(label="Tak, miejsce jest zamknięte", required=True,
                                       error_messages={"required": "Potwierdź, że miejsce jest zamknięte."})
    notatka = forms.CharField(label="Skąd wiesz?", max_length=300, required=False)


class UzyjWPlanieForm(NFForm):
    wyjazd = forms.TypedChoiceField(label="Wyjazd", coerce=int)
    dzien = forms.DateField(label="Dzień", widget=DateInput())
    godzina = forms.TimeField(label="Godzina", widget=TimeInput())
    sprawdzone = forms.BooleanField(label="Sprawdziłem aktualne opinie (ocena starsza niż 2–3 lata)", required=False)

    def __init__(self, *args, wymagaj_sprawdzenia=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["wyjazd"].choices = [(w.id, w.nazwa) for w in mock.get_trips() if w.status in ("pomysl", "planowany")]
        self.wymagaj_sprawdzenia = wymagaj_sprawdzenia
        if not wymagaj_sprawdzenia:
            del self.fields["sprawdzone"]

    def clean(self):
        d = super().clean()
        if self.wymagaj_sprawdzenia and not d.get("sprawdzone"):
            self.add_error("sprawdzone", "Ocena jest stara: najpierw sprawdź, czy nie zmieniła się kuchnia lub właściciel.")
        w = mock.get_trip(d["wyjazd"]) if d.get("wyjazd") else None
        if w and w.od and w.do and d.get("dzien") and not (w.od <= d["dzien"] <= w.do):
            self.add_error("dzien", f"Dzień spoza wyjazdu ({w.od:%d.%m.%Y} – {w.do:%d.%m.%Y}).")
        return d


class FiltrBazyForm(NFForm):
    miasto = forms.ChoiceField(label="Miasto", required=False)
    typ = forms.ChoiceField(label="Rodzaj", required=False, choices=[("", "wszystkie")] + list(mock.TYPY_MIEJSC.items()))
    min_ocena = forms.TypedChoiceField(label="Ocena od", required=False, coerce=int, empty_value=None,
                                       choices=[("", "dowolna")] + [(n, f"{n}+") for n in range(5, 11)])
    wrocilbym = forms.ChoiceField(label="Wróciłbym", required=False,
                                  choices=[("", "obojętnie")] + list(mock.WROCILBYM.items()))
    ocena_od = forms.DateField(label="Oceny od daty", required=False, widget=DateInput())

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["miasto"].choices = [("", "wszystkie")] + [(m, m) for m in mock.get_cities()]


class KalibracjaForm(NFForm):
    miejsce = forms.TypedChoiceField(label="Miejsce wzorcowe", coerce=int)
    ocena = forms.TypedChoiceField(label="Ocena dziś", coerce=int, widget=forms.RadioSelect)
    uwagi = forms.CharField(label="Co się zmieniło w mojej skali?", required=False,
                            widget=forms.Textarea(attrs={"rows": 2}), max_length=500)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["miejsce"].choices = [(m.id, m.nazwa) for m, _ in mock.get_calibration()]
        self.fields["ocena"].choices = _skala_choices()
