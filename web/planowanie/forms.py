"""Formularze modułu planowanie (planowanie + kariera i szukanie pracy)."""

from __future__ import annotations

from django import forms
from django.utils import timezone

from wspolne import mock as wspolne_mock
from wspolne.forms import DateInput, DateTimeInput, NFForm

from . import mock

UMOWY = [("UoP", "umowa o pracę"), ("B2B", "B2B"), ("zlecenie", "zlecenie")]
TRYBY = [("zdalnie", "zdalnie"), ("hybrydowo", "hybrydowo"), ("stacjonarnie", "stacjonarnie")]


def _kwota(label, required=True):
    return forms.DecimalField(label=label, required=required, min_value=0, max_digits=10, decimal_places=2)


class CelForm(NFForm):
    poziom = forms.ChoiceField(label="Poziom", choices=list(mock.POZIOMY_CELOW.items()))
    tytul = forms.CharField(label="Cel", max_length=200)
    okres = forms.CharField(label="Okres", max_length=10, help_text="Np. 2027, 2027-Q1, 2027-01.")
    rodzic = forms.TypedChoiceField(label="Cel nadrzędny", required=False, coerce=int, empty_value=None)
    miernik = forms.CharField(label="Po czym poznam, że zrobione", required=False, max_length=200)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # TODO(backend): cele nadrzędne — planowanie.mock.get_goals()
        self.fields["rodzic"].choices = [("", "— brak —")] + [
            (c.id, f"{c.okres}: {c.tytul}") for c in mock.get_goals() if c.poziom != "miesiac"
        ]

    def clean(self):
        d = super().clean()
        if d.get("poziom") in ("kwartal", "miesiac") and not d.get("rodzic"):
            self.add_error("rodzic", "Cel kwartalny i miesięczny wymaga celu nadrzędnego.")
        if d.get("poziom") == "rok" and d.get("rodzic"):
            self.add_error("rodzic", "Cel roczny nie ma celu nadrzędnego.")
        return d


class ZadanieForm(NFForm):
    tytul = forms.CharField(label="Zadanie", max_length=200)
    termin = forms.DateField(label="Termin", required=False, widget=DateInput())
    czas_min = forms.IntegerField(label="Szacowany czas (min)", required=False, min_value=5, max_value=24 * 60)
    projekt = forms.CharField(label="Projekt", required=False, max_length=100)
    priorytet = forms.ChoiceField(label="Priorytet", choices=[(k, v) for k, v in mock.PRIORYTETY.items() if k != "usun"])
    blok_w_kalendarzu = forms.BooleanField(label="Zarezerwuj blok czasu w kalendarzu", required=False)

    def clean(self):
        d = super().clean()
        if d.get("blok_w_kalendarzu") and not (d.get("termin") and d.get("czas_min")):
            self.add_error("blok_w_kalendarzu", "Blok w kalendarzu wymaga terminu i czasu.")
        if d.get("priorytet") == "dzis" and d.get("termin") and d["termin"] < timezone.localdate():
            self.add_error("termin", "Zadanie na dziś nie może mieć terminu w przeszłości.")
        return d


class InboxForm(NFForm):
    tekst = forms.CharField(label="Co wpadło?", max_length=300)


class PriorytetForm(NFForm):
    """Decyzja „Priorytet?” dla pozycji inboxu."""

    id = forms.IntegerField(widget=forms.HiddenInput)
    priorytet = forms.ChoiceField(label="Priorytet?", choices=list(mock.PRIORYTETY.items()), widget=forms.RadioSelect)
    termin = forms.DateField(label="Termin (dla „dziś” i „plan tygodnia”)", required=False, widget=DateInput())


class PrzegladForm(NFForm):
    przenies = forms.TypedMultipleChoiceField(label="Przenieś na następny tydzień", coerce=int, required=False,
                                              widget=forms.CheckboxSelectMultiple)
    notatka = forms.CharField(label="Co poszło dobrze, co poprawić", required=False, widget=forms.Textarea(attrs={"rows": 4}))
    korekta_planu = forms.BooleanField(label="Skoryguj plan tygodnia", required=False)

    def __init__(self, *args, niezrobione=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["przenies"].choices = [(z.id, z.tytul) for z in niezrobione]


class CelZawodowyForm(NFForm):
    stanowisko = forms.CharField(label="Stanowisko", max_length=150)
    branza = forms.CharField(label="Branża", max_length=150)
    widelki_od = _kwota("Widełki od (brutto / mies.)")
    widelki_do = _kwota("Widełki do (brutto / mies.)")
    tryb = forms.ChoiceField(label="Tryb pracy", choices=TRYBY)
    termin = forms.DateField(label="Do kiedy", required=False, widget=DateInput())
    cel_na_rok = forms.BooleanField(label="Dodaj jako cel roczny", required=False)

    fieldsets = [("Cel", ["stanowisko", "branza", "tryb", "termin"]), ("Wynagrodzenie", ["widelki_od", "widelki_do"]),
                 ("", ["cel_na_rok"])]

    def clean(self):
        d = super().clean()
        if d.get("widelki_od") and d.get("widelki_do") and d["widelki_do"] < d["widelki_od"]:
            self.add_error("widelki_do", "Górna granica mniejsza niż dolna.")
        if d.get("termin") and d["termin"] <= timezone.localdate():
            self.add_error("termin", "Termin musi być w przyszłości.")
        return d


class OfertaForm(NFForm):
    """Oferta z innych źródeł (polecenia, networking, wydarzenia, staże, freelance)."""

    stanowisko = forms.CharField(label="Stanowisko", max_length=150)
    firma = forms.CharField(label="Firma", max_length=150)
    zrodlo = forms.ChoiceField(label="Źródło", choices=list(mock.ZRODLA_OFERT.items()))
    link = forms.URLField(label="Link do ogłoszenia", required=False, assume_scheme="https")
    widelki_od = _kwota("Widełki od", required=False)
    widelki_do = _kwota("Widełki do", required=False)
    lokalizacja = forms.CharField(label="Lokalizacja / tryb", max_length=150, required=False)
    umowa = forms.ChoiceField(label="Umowa", choices=UMOWY)
    wymagania = forms.CharField(label="Wymagania", required=False, widget=forms.Textarea(attrs={"rows": 3}),
                                help_text="Po przecinku, np. Linux, Docker, AWS.")

    fieldsets = [("Oferta", ["stanowisko", "firma", "zrodlo", "link", "lokalizacja"]),
                 ("Warunki", ["umowa", "widelki_od", "widelki_do"]), ("Wymagania", ["wymagania"])]

    def clean(self):
        d = super().clean()
        if d.get("widelki_od") and d.get("widelki_do") and d["widelki_do"] < d["widelki_od"]:
            self.add_error("widelki_do", "Górna granica mniejsza niż dolna.")
        return d


class OdrzucForm(NFForm):
    oferta_id = forms.IntegerField(widget=forms.HiddenInput)
    powod = forms.CharField(label="Powód odrzucenia", max_length=300, widget=forms.Textarea(attrs={"rows": 3}))


class DopasowanieCVForm(NFForm):
    wersja_cv = forms.TypedChoiceField(label="Wersja CV", coerce=int)
    zmiany = forms.CharField(label="Co dopasować pod tę ofertę", required=False, widget=forms.Textarea(attrs={"rows": 4}),
                             help_text="Słowa kluczowe, kolejność projektów, podsumowanie.")
    list_motywacyjny = forms.FileField(label="List motywacyjny (PDF)", required=False)
    data_wyslania = forms.DateField(label="Data wysłania", widget=DateInput())
    kontakt = forms.TypedChoiceField(label="Kontakt (rekruter)", required=False, coerce=int, empty_value=None)
    link = forms.URLField(label="Link do aplikacji", required=False, assume_scheme="https")

    fieldsets = [("Dopasowanie CV", ["wersja_cv", "zmiany", "list_motywacyjny"]),
                 ("Aplikacja wysłana", ["data_wyslania", "link", "kontakt"])]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # TODO(backend): dokumenty CV — planowanie.mock.get_career_documents(); kontakty — wspolne.mock.get_contacts("rekruter")
        self.fields["wersja_cv"].choices = [(d.id, d.nazwa) for d in mock.get_career_documents() if d.typ.startswith("CV")]
        self.fields["kontakt"].choices = [("", "— brak —")] + [
            (k.id, f"{k.imie} {k.nazwisko[:1]}.") for k in wspolne_mock.get_contacts("rekruter")
        ]
        self.fields["data_wyslania"].initial = timezone.localdate()

    def clean_list_motywacyjny(self):
        f = self.cleaned_data.get("list_motywacyjny")
        if f and not f.name.lower().endswith(".pdf"):
            raise forms.ValidationError("List motywacyjny musi być w PDF.")
        return f

    def clean_data_wyslania(self):
        d = self.cleaned_data["data_wyslania"]
        if d > timezone.localdate():
            raise forms.ValidationError("Data wysłania nie może być w przyszłości.")
        return d


class FollowupForm(NFForm):
    rekrutacja_id = forms.IntegerField(widget=forms.HiddenInput)
    data = forms.DateField(label="Przypomnij w dniu", widget=DateInput())
    tresc = forms.CharField(label="Treść follow-upu", required=False, widget=forms.Textarea(attrs={"rows": 3}))

    def clean_data(self):
        d = self.cleaned_data["data"]
        if d < timezone.localdate():
            raise forms.ValidationError("Data przypomnienia nie może być w przeszłości.")
        return d


class EtapForm(NFForm):
    rekrutacja_id = forms.IntegerField(widget=forms.HiddenInput)
    nazwa = forms.ChoiceField(label="Etap", choices=[("rozmowa HR", "rozmowa HR"), ("rozmowa techniczna", "rozmowa techniczna"),
                                                     ("zadanie rekrutacyjne", "zadanie rekrutacyjne"), ("inne", "inne")])
    data = forms.DateTimeField(label="Termin", widget=DateTimeInput())
    notatka = forms.CharField(label="Notatka", required=False, widget=forms.Textarea(attrs={"rows": 3}))
    do_kalendarza = forms.BooleanField(label="Dodaj termin rozmowy do kalendarza", required=False, initial=True)


class OdmowaForm(NFForm):
    rekrutacja_id = forms.IntegerField(widget=forms.HiddenInput)
    czego_zabraklo = forms.CharField(label="Czego zabrakło", max_length=500, widget=forms.Textarea(attrs={"rows": 3}))
    do_wiedzy = forms.BooleanField(label="Dodaj braki do nadrobienia w module Wiedza", required=False, initial=True)


class NegocjacjeForm(NFForm):
    rekrutacja_id = forms.IntegerField(widget=forms.HiddenInput)
    wynagrodzenie = _kwota("Wynagrodzenie (brutto / mies.)")
    umowa = forms.ChoiceField(label="Umowa", choices=UMOWY)
    data_startu = forms.DateField(label="Data startu", widget=DateInput())
    notatki = forms.CharField(label="Notatki", required=False, widget=forms.Textarea(attrs={"rows": 3}))

    def clean_data_startu(self):
        d = self.cleaned_data["data_startu"]
        if d <= timezone.localdate():
            raise forms.ValidationError("Data startu musi być w przyszłości.")
        return d


class DecyzjaForm(NFForm):
    rekrutacja_id = forms.IntegerField(widget=forms.HiddenInput)
    decyzja = forms.ChoiceField(label="Decyzja", choices=[("przyjmuje", "przyjmuję"), ("odrzucam", "odrzucam")],
                                widget=forms.RadioSelect)
    uzasadnienie = forms.CharField(label="Uzasadnienie", required=False, widget=forms.Textarea(attrs={"rows": 3}))
