"""Formularze modułu wiedza."""

from __future__ import annotations

from django import forms
from django.utils import timezone

from wspolne.forms import DateInput, DateTimeInput, NFForm, TimeInput

SKALA = [(str(i), str(i)) for i in range(1, 6)]


class SamoocenaForm(NFForm):
    """Samoocena 1–5 dla każdego zagadnienia (pola z_<id> tworzone dynamicznie)."""

    def __init__(self, *args, zagadnienia=(), **kwargs):
        super().__init__(*args, **kwargs)
        grupy: dict[str, list[str]] = {}
        for z in zagadnienia:
            nazwa = f"z_{z.id}"
            self.fields[nazwa] = forms.TypedChoiceField(
                label=z.nazwa, choices=SKALA, coerce=int, widget=forms.RadioSelect, initial=str(z.samoocena),
                help_text="1 = nie znam, 5 = umiem wytłumaczyć innym",
            )
            grupy.setdefault(z.dzial, []).append(nazwa)
        self.fieldsets = list(grupy.items())


class SesjaForm(NFForm):
    data = forms.DateField(label="Dzień", widget=DateInput())
    godz_od = forms.TimeField(label="Od", widget=TimeInput())
    godz_do = forms.TimeField(label="Do", widget=TimeInput())
    temat = forms.CharField(label="Temat / zagadnienia", max_length=200)
    do_kalendarza = forms.BooleanField(label="Dodaj blok do kalendarza", required=False, initial=True)

    def clean(self):
        d = super().clean()
        if d.get("data") and d["data"] < timezone.localdate():
            self.add_error("data", "Sesja nie może być w przeszłości.")
        if d.get("godz_od") and d.get("godz_do") and d["godz_do"] <= d["godz_od"]:
            self.add_error("godz_do", "Koniec musi być po starcie.")
        return d


class EgzaminProbnyForm(NFForm):
    """Wynik egzaminu próbnego per dział (pola d_<n> tworzone dynamicznie)."""

    data = forms.DateField(label="Data podejścia", widget=DateInput())
    zrodlo = forms.CharField(label="Źródło testu", max_length=120, required=False)

    def __init__(self, *args, dzialy=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.dzialy = list(dzialy)
        nazwy = []
        for i, dz in enumerate(self.dzialy):
            n = f"d_{i}"
            self.fields[n] = forms.IntegerField(label=f"{dz} (%)", min_value=0, max_value=100)
            nazwy.append(n)
        self.fieldsets = [("Podejście", ["data", "zrodlo"]), ("Wynik per dział", nazwy)]

    def clean_data(self):
        d = self.cleaned_data["data"]
        if d > timezone.localdate():
            raise forms.ValidationError("Data podejścia nie może być w przyszłości.")
        return d


class RejestracjaForm(NFForm):
    termin = forms.DateTimeField(label="Termin egzaminu", widget=DateTimeInput())
    tryb = forms.ChoiceField(label="Tryb", choices=[("osrodek", "ośrodek egzaminacyjny"), ("online", "online (proctoring)")],
                             widget=forms.RadioSelect, initial="osrodek")
    numer = forms.CharField(label="Numer rejestracji", required=False, max_length=60)
    koszt = forms.DecimalField(label="Koszt (zł)", required=False, min_value=0, max_digits=8, decimal_places=2)

    def clean_termin(self):
        t = self.cleaned_data["termin"]
        if timezone.is_naive(t):
            t = timezone.make_aware(t)
        if t <= timezone.now():
            raise forms.ValidationError("Termin egzaminu musi być w przyszłości.")
        return t


class WynikForm(NFForm):
    wynik = forms.ChoiceField(label="Wynik", choices=[("zdany", "zdany"), ("niezdany", "niezdany")], widget=forms.RadioSelect)
    procent = forms.IntegerField(label="Wynik (%)", min_value=0, max_value=100)
    wazny_do = forms.DateField(label="Certyfikat ważny do", required=False, widget=DateInput())
    link_odznaki = forms.URLField(label="Link do odznaki", required=False)
    termin_poprawki = forms.DateField(label="Termin poprawki", required=False, widget=DateInput(),
                                      help_text="Przy niezdanym: kiedy podejście ponownie.")
    raport = forms.CharField(label="Raport: słabe działy", required=False, widget=forms.Textarea(attrs={"rows": 3}))

    fieldsets = [
        ("Wynik", ["wynik", "procent"]),
        ("Zdany: certyfikat", ["wazny_do", "link_odznaki"]),
        ("Niezdany: raport z egzaminu", ["termin_poprawki", "raport"]),
    ]

    def __init__(self, *args, prog=70, **kwargs):
        super().__init__(*args, **kwargs)
        self.prog = prog

    def clean(self):
        d = super().clean()
        w, p = d.get("wynik"), d.get("procent")
        if w == "zdany" and p is not None and p < self.prog:
            self.add_error("procent", f"Wynik poniżej progu zdania ({self.prog}%) — sprawdź, czy egzamin na pewno zdany.")
        if w == "niezdany":
            tp = d.get("termin_poprawki")
            if not tp:
                self.add_error("termin_poprawki", "Podaj termin poprawki.")
            elif tp <= timezone.localdate():
                self.add_error("termin_poprawki", "Termin poprawki musi być w przyszłości.")
        return d


class DowodForm(NFForm):
    umiejetnosc = forms.ChoiceField(label="Umiejętność")
    poziom = forms.TypedChoiceField(label="Poziom (1–5)", choices=SKALA, coerce=int, widget=forms.RadioSelect)
    dowod = forms.CharField(label="Dowód (certyfikat, projekt, runbook, link)", max_length=300)

    def __init__(self, *args, umiejetnosci=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["umiejetnosc"].choices = [(u, u) for u in umiejetnosci]


class RunbookForm(NFForm):
    tytul = forms.CharField(label="Tytuł", max_length=200)
    incydent = forms.CharField(label="Incydent (co się stało)", max_length=500, widget=forms.Textarea(attrs={"rows": 2}))
    kroki = forms.CharField(label="Kroki (jeden w linii)", widget=forms.Textarea(attrs={"rows": 6}))
    zrodlo = forms.ChoiceField(label="Źródło", choices=[("praca", "praca"), ("homelab", "homelab")])

    def clean_kroki(self):
        kroki = [k.strip() for k in self.cleaned_data["kroki"].splitlines() if k.strip()]
        if len(kroki) < 2:
            raise forms.ValidationError("Runbook potrzebuje co najmniej dwóch kroków.")
        return kroki

