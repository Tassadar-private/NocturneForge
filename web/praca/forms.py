"""Formularze modułu praca."""

from __future__ import annotations

from decimal import Decimal

from django import forms
from django.utils import timezone

from wspolne import mock as wspolne_mock
from wspolne.forms import DateInput, NFForm

from . import mock

UMOWY = list(mock.FORMY_UMOWY.items())


def _kwota(label, required=True, **kw):
    return forms.DecimalField(label=label, required=required, min_value=0, max_digits=10, decimal_places=2, **kw)


class ZgloszenieForm(NFForm):
    obszar = forms.ChoiceField(label="Obszar")
    tytul = forms.CharField(label="Problem", max_length=200)
    opis = forms.CharField(label="Opis", required=False, widget=forms.Textarea(attrs={"rows": 4}))
    zglaszajacy = forms.CharField(label="Kto zgłasza (imię i inicjał)", max_length=60, required=False)
    priorytet = forms.ChoiceField(label="Priorytet", choices=[("niski", "niski"), ("normalny", "normalny"), ("wysoki", "wysoki")],
                                  initial="normalny")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # TODO(backend): obszary — praca.mock.get_areas()
        self.fields["obszar"].choices = [(a.slug, a.nazwa) for a in mock.get_areas()]


class RunbookForm(NFForm):
    tytul = forms.CharField(label="Tytuł", max_length=200)
    obszar = forms.ChoiceField(label="Obszar")
    incydent = forms.CharField(label="Incydent (objaw)", max_length=300)
    kroki = forms.CharField(label="Kroki", widget=forms.Textarea(attrs={"rows": 6}), help_text="Jeden krok w linii.")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["obszar"].choices = [(a.slug, a.nazwa) for a in mock.get_areas()]

    def clean_kroki(self):
        kroki = [k.strip() for k in self.cleaned_data["kroki"].splitlines() if k.strip()]
        if len(kroki) < 2:
            raise forms.ValidationError("Runbook potrzebuje co najmniej 2 kroków.")
        return kroki


class WersjaCVForm(NFForm):
    nazwa = forms.CharField(label="Nazwa wersji", max_length=100)
    plik = forms.FileField(label="Plik CV (PDF)")
    typ_stanowiska = forms.CharField(label="Pod jaki typ stanowiska", max_length=100)
    jezyk = forms.ChoiceField(label="Język", choices=[("PL", "PL"), ("EN", "EN")])

    def clean_plik(self):
        f = self.cleaned_data["plik"]
        if not f.name.lower().endswith(".pdf"):
            raise forms.ValidationError("CV musi być w PDF.")
        if f.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Plik większy niż 5 MB.")
        return f


class AplikacjaForm(NFForm):
    firma = forms.CharField(label="Firma", max_length=150)
    stanowisko = forms.CharField(label="Stanowisko", max_length=150)
    data = forms.DateField(label="Data wysłania", widget=DateInput())
    wersja_cv = forms.TypedChoiceField(label="Wysłane CV", coerce=int)
    list_motywacyjny = forms.FileField(label="List motywacyjny", required=False)
    ogloszenie_link = forms.URLField(label="Link do ogłoszenia", required=False, assume_scheme="https")
    ogloszenie_tresc = forms.CharField(label="Kopia treści ogłoszenia", widget=forms.Textarea(attrs={"rows": 5}),
                                       help_text="Ogłoszenia znikają — wklej treść.")
    ogloszenie_zrzut = forms.FileField(label="Zrzut strony (PNG/PDF)", required=False)
    rekruter = forms.TypedChoiceField(label="Rekruter (kontakt)", coerce=int, required=False, empty_value=None)
    widelki_od = _kwota("Widełki z ogłoszenia: od", required=False)
    widelki_do = _kwota("Widełki z ogłoszenia: do", required=False)
    podana_kwota = _kwota("Kwota, którą podałem", required=False)
    umowa = forms.ChoiceField(label="Umowa", choices=UMOWY)

    fieldsets = [
        ("Wysłane CV", ["firma", "stanowisko", "data", "wersja_cv", "list_motywacyjny"]),
        ("Kopia ogłoszenia", ["ogloszenie_link", "ogloszenie_tresc", "ogloszenie_zrzut"]),
        ("Firma i kontakt", ["rekruter"]),
        ("Pieniądze w tej ofercie", ["umowa", "widelki_od", "widelki_do", "podana_kwota"]),
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # TODO(backend): wersje CV — praca.mock.get_cv_versions(); rekruterzy — wspolne.mock.get_contacts("rekruter")
        self.fields["wersja_cv"].choices = [(c.id, c.nazwa) for c in mock.get_cv_versions()]
        self.fields["rekruter"].choices = [("", "— brak —")] + [
            (k.id, f"{k.imie} {k.nazwisko[:1]}.") for k in wspolne_mock.get_contacts("rekruter")
        ]
        self.fields["data"].initial = timezone.localdate()

    def clean(self):
        d = super().clean()
        if d.get("widelki_od") and d.get("widelki_do") and d["widelki_do"] < d["widelki_od"]:
            self.add_error("widelki_do", "Górna granica mniejsza niż dolna.")
        if d.get("data") and d["data"] > timezone.localdate():
            self.add_error("data", "Data wysłania nie może być w przyszłości.")
        return d


class CelowanieForm(NFForm):
    """Kalkulator „W jaką ofertę celować” (GET, przeliczenie na żywo)."""

    stanowisko = forms.ChoiceField(label="Stanowisko (widełki rynkowe)")
    koszty_zycia = _kwota("Moje koszty życia / mies.")
    obecne_netto = _kwota("Obecne zarobki netto")
    bufor = forms.IntegerField(label="Bufor bezpieczeństwa (%)", min_value=0, max_value=100, initial=15)
    forma = forms.ChoiceField(label="Forma umowy", choices=UMOWY, initial="UoP")
    oczekiwane_netto = _kwota("Oczekiwane netto (opcjonalnie)", required=False)
    narzut = forms.IntegerField(label="Narzut do negocjacji (%)", min_value=0, max_value=50, initial=10)

    fieldsets = [
        ("Moje minimum", ["koszty_zycia", "obecne_netto", "bufor"]),
        ("Rynek i forma umowy", ["stanowisko", "forma", "oczekiwane_netto"]),
        ("Negocjacje", ["narzut"]),
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # TODO(backend): praca.mock.get_market_ranges()
        self.fields["stanowisko"].choices = [
            (f"{w.stanowisko}|{w.poziom}", f"{w.stanowisko} ({w.poziom})") for w in mock.get_market_ranges()
        ]

    def mediana(self) -> Decimal:
        st, poziom = self.cleaned_data["stanowisko"].split("|")
        w = next(w for w in mock.get_market_ranges(st) if w.poziom == poziom)
        return w.mediana
