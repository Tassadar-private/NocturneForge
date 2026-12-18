from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django import forms

from wspolne.forms import DateInput, NFForm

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
    nazwa = forms.CharField(label="Nazwa / firma", max_length=200)
    rola = forms.ChoiceField(label="Rola", choices=[("serwis", "serwis"), ("administracja", "administracja")])
    telefon = forms.RegexField(label="Telefon", required=False, regex=r"^[+0-9 ()-]{7,20}$",
                               error_messages={"invalid": "Podaj poprawny numer telefonu."})
    email = forms.EmailField(label="E-mail", required=False)

    def clean(self):
        d = super().clean()
        if not d.get("telefon") and not d.get("email") and not self.errors:
            raise forms.ValidationError("Podaj telefon albo e-mail.")
        return d


class PokojForm(NFForm):
    nazwa = forms.CharField(label="Nazwa", max_length=100)
    poziom = forms.ChoiceField(label="Poziom", choices=[("pokoj", "pokój"), ("szafa", "szafa / schowek"), ("polka", "półka")])
    rodzic = forms.TypedChoiceField(label="Wewnątrz", coerce=int)
    kod_qr = forms.CharField(label="Kod QR", required=False, max_length=40, help_text="Naklejka na półce (opcjonalnie).")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["rodzic"].choices = [(l.id, l.nazwa) for l in mock.get_locations() if l.poziom != "polka"]
