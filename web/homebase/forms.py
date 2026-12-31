from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django import forms

from wspolne import services
from wspolne.forms import DateInput, NFForm
from wspolne.models import Kontakt, Lokalizacja

from . import mock

STREFY = [("Europe/Warsaw", "Europe/Warsaw"), ("Europe/London", "Europe/London"), ("UTC", "UTC")]


class LokalizacjaBazowaForm(NFForm):
    adres = forms.CharField(label="Adres", max_length=300)
    strefa_czasowa = forms.ChoiceField(label="Strefa czasowa", choices=STREFY)
    domyslne_miejsce_wydarzen = forms.CharField(
        label="Domyślne miejsce wydarzeń", max_length=300,
        help_text="Wpisywane w nowych wydarzeniach kalendarza.",
    )

    def clean_strefa_czasowa(self):
        try:
            ZoneInfo(self.cleaned_data["strefa_czasowa"])
        except (ZoneInfoNotFoundError, ValueError):
            raise forms.ValidationError("Nieznana strefa czasowa.")
        return self.cleaned_data["strefa_czasowa"]


class MiejscePobytuForm(NFForm):
    nazwa = forms.CharField(label="Nazwa", max_length=200)
    typ = forms.ChoiceField(label="Typ", choices=[("praca", "praca"), ("uczelnia", "uczelnia"), ("wyjazd", "wyjazd"), ("inne", "inne")])
    adres = forms.CharField(label="Adres", max_length=300)
    od = forms.DateField(label="Od", required=False, widget=DateInput())
    do = forms.DateField(label="Do", required=False, widget=DateInput())

    def clean(self):
        d = super().clean()
        if d.get("od") and d.get("do") and d["do"] < d["od"]:
            self.add_error("do", "Data końca przed datą początku.")
        if d.get("typ") == "wyjazd" and not d.get("od"):
            self.add_error("od", "Dla wyjazdu podaj datę początku.")
        return d


class ObowiazekForm(NFForm):
    nazwa = forms.CharField(label="Obowiązek", max_length=200)
    rodzaj = forms.ChoiceField(label="Rodzaj", choices=[("sprzątanie", "sprzątanie"), ("pranie", "pranie"), ("śmieci", "śmieci"), ("inne", "inne")])
    co_ile_dni = forms.IntegerField(label="Co ile dni", min_value=1, max_value=365)
    pokoj = forms.CharField(label="Pokój", required=False, max_length=100)


class WykonanoForm(NFForm):
    obowiazek_id = forms.TypedChoiceField(label="Obowiązek", coerce=int)
    data = forms.DateField(label="Data wykonania", widget=DateInput())

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["obowiazek_id"].choices = [(o.id, o.nazwa) for o in mock.get_chores()]


class KontaktForm(NFForm):
    imie = forms.CharField(label="Imię albo nazwa firmy", max_length=100)
    nazwisko = forms.CharField(label="Nazwisko", required=False, max_length=100, help_text="Przy firmie zostaw puste.")
    rola = forms.ChoiceField(label="Kto to", choices=list(Kontakt.ROLE.items()))
    telefon = forms.RegexField(label="Telefon", required=False, regex=r"^[+0-9 ()-]{7,20}$",
                               error_messages={"invalid": "Podaj poprawny numer telefonu."})
    email = forms.EmailField(label="E-mail", required=False, max_length=254)

    def clean(self):
        d = super().clean()
        if not d.get("telefon") and not d.get("email") and not self.errors:
            raise forms.ValidationError("Podaj telefon albo e-mail.")
        return d


class PokojForm(NFForm):
    """Miejsce w drzewie dom › pokój › szafa › półka. Leży zawsze w czymś większym od siebie."""

    nazwa = forms.CharField(label="Nazwa", max_length=100)
    poziom = forms.ChoiceField(label="Co to jest", choices=list(Lokalizacja.POZIOMY.items()))
    rodzic = forms.TypedChoiceField(label="Wewnątrz", coerce=int, required=False, empty_value=None,
                                    help_text="Dom albo mieszkanie nie leży w niczym, zostaw puste.")
    kod_qr = forms.CharField(label="Kod QR", required=False, max_length=40, help_text="Naklejka na półce (opcjonalnie).")

    def __init__(self, *args, miejsce=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.id_miejsca = miejsce.id if miejsce else None
        self.miejsca = {m.id: m for m in services.get_locations()}
        self.fields["rodzic"].choices = [("", "—")] + [
            (id, sciezka) for id, sciezka in services.sciezki_lokalizacji(self.miejsca.values())
            if self.miejsca[id].poziom != "polka" and id != self.id_miejsca]

    def clean_kod_qr(self):
        kod = self.cleaned_data["kod_qr"].upper()
        if kod and any(m.kod_qr.upper() == kod and m.id != self.id_miejsca for m in self.miejsca.values()):
            raise forms.ValidationError("Ten kod ma już inne miejsce.")
        return kod

    def clean(self):
        d = super().clean()
        if self.errors:
            return d
        kolejnosc = list(Lokalizacja.POZIOMY)
        ranga = kolejnosc.index(d["poziom"])
        if d["poziom"] == "dom":
            if d["rodzic"]:
                self.add_error("rodzic", "Dom albo mieszkanie nie leży w niczym. Zostaw to pole puste.")
        elif not d["rodzic"]:
            self.add_error("rodzic", "Wybierz, w czym to jest. Jeśli lista jest pusta, najpierw dodaj dom albo mieszkanie.")
        elif kolejnosc.index(self.miejsca[d["rodzic"]].poziom) >= ranga:
            self.add_error("rodzic", "To miejsce musi leżeć w czymś większym: półka w szafie, szafa w pokoju, pokój w domu.")
        # Zmieniane miejsce musi zostać większe od wszystkiego, co w nim leży (to wyklucza też pętle).
        if any(m.rodzic_id == self.id_miejsca and kolejnosc.index(m.poziom) <= ranga
               for m in self.miejsca.values() if self.id_miejsca):
            self.add_error("poziom", "W środku są już miejsca tej wielkości albo większe. Najpierw je przenieś.")
        if any(m.nazwa.casefold() == d["nazwa"].casefold() and m.rodzic_id == d["rodzic"] and m.id != self.id_miejsca
               for m in self.miejsca.values()):
            self.add_error("nazwa", "Takie miejsce już tu jest.")
        return d
