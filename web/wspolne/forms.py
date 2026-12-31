"""Bazowe elementy formularzy NocturneForge."""

from django import forms
from django.conf import settings

from .mock import GRUPY_GOSCI
from .models import Kategoria


class NFForm(forms.Form):
    """Formularz z opcjonalnym podziałem pól na grupy (<fieldset>).

    fieldsets = [("Legenda", ["pole1", "pole2"]), ...]
    Pola niewymienione trafiają do grupy bez legendy na końcu.
    """

    fieldsets: list[tuple[str, list[str]]] = []

    def grupy(self):
        uzyte = set()
        wynik = []
        for legenda, nazwy in self.fieldsets:
            pola = [self[n] for n in nazwy if n in self.fields]
            uzyte.update(nazwy)
            if pola:
                wynik.append((legenda, pola))
        reszta = [self[n] for n in self.fields if n not in uzyte]
        if reszta:
            wynik.append(("", reszta))
        return wynik


class DateInput(forms.DateInput):
    input_type = "date"

    def __init__(self, attrs=None):
        super().__init__(attrs=attrs, format="%Y-%m-%d")


class TimeInput(forms.TimeInput):
    input_type = "time"

    def __init__(self, attrs=None):
        super().__init__(attrs=attrs, format="%H:%M")


class DateTimeInput(forms.DateTimeInput):
    input_type = "datetime-local"

    def __init__(self, attrs=None):
        super().__init__(attrs=attrs, format="%Y-%m-%dT%H:%M")


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    """Pole na kilka plików (Django nie ma go wbudowanego)."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        pojedyncze = super().clean
        if isinstance(data, (list, tuple)):
            return [pojedyncze(d, initial) for d in data]
        return pojedyncze(data, initial) if data else []


class SzukajForm(NFForm):
    q = forms.CharField(label="Szukaj", required=False, max_length=200)


class LogowanieForm(NFForm):
    """Logowanie: konta Django (z bazą) albo lokalne konto (bez bazy).
    Hasło nigdy nie wraca do szablonu (render_value=False)."""

    login = forms.CharField(
        label="Login lub e-mail", max_length=150,
        widget=forms.TextInput(attrs={"autocomplete": "username", "autocapitalize": "none", "spellcheck": "false"}),
    )
    haslo = forms.CharField(
        label="Hasło", max_length=128, strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}, render_value=False),
    )
    zapamietaj = forms.BooleanField(label="Zapamiętaj mnie na tym urządzeniu", required=False)
    next = forms.CharField(required=False, widget=forms.HiddenInput)

    def clean_login(self):
        return self.cleaned_data["login"].strip()


class PodgladRoliForm(forms.Form):
    """Przełącznik podglądu (tylko przy settings.NF_PODGLAD_ROLI): właściciel / gość wybranej osoby / anonim."""

    widok = forms.ChoiceField(label="Oglądaj jako")
    next = forms.CharField(required=False, widget=forms.HiddenInput)

    def __init__(self, *args, osoby=(), **kwargs):
        super().__init__(*args, **kwargs)
        wybory = [("wlasciciel", "Właściciel")]
        for o in osoby:
            dop = " — dostęp wygasł" if o.wygasla else ""
            wybory.append((f"gosc:{o.id}", f"Gość: {o.nazwa} ({o.grupa_nazwa}){dop}"))
        wybory += [("gosc", "Gość bez przyznanych modułów"), ("anonim", "Anonim (niezalogowany)")]
        self.fields["widok"].choices = wybory


class OsobaForm(NFForm):
    """Dodanie osoby z dostępem (dialog na ekranie „Dostępy”)."""

    nazwa = forms.CharField(label="Imię lub nick", max_length=80)
    grupa = forms.ChoiceField(label="Grupa", choices=list(GRUPY_GOSCI.items()))
    login = forms.CharField(
        label="Login", required=False, max_length=150,
        widget=forms.TextInput(attrs={"autocomplete": "off", "autocapitalize": "none", "spellcheck": "false"}),
        help_text="Puste = utworzę go z imienia. Hasło ustawisz w następnym kroku.",
    )
    moduly = forms.MultipleChoiceField(
        label="Dodatkowe moduły", required=False, widget=forms.CheckboxSelectMultiple,
        help_text="Tylko moduły z gotowym widokiem gościa. Prezenty i Kalendarz każdy gość widzi zawsze.",
    )
    wazne_do = forms.DateField(label="Ważne do", required=False, widget=DateInput,
                               help_text="Puste = bezterminowo.")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not settings.NF_BAZA:
            del self.fields["login"]  # bez bazy nie ma kont
        from .dostep import DO_PRZYZNANIA
        from .nav import MODULY_PO_APP

        self.fields["moduly"].choices = sorted(
            ((app, MODULY_PO_APP[app].nazwa) for app in DO_PRZYZNANIA if app in MODULY_PO_APP),
            key=lambda w: w[1],
        )

    def clean_nazwa(self):
        return self.cleaned_data["nazwa"].strip()

    def clean(self):
        dane = super().clean()
        if "login" in self.fields and dane.get("nazwa") and "login" not in self.errors:
            from . import osoby

            login = (dane.get("login") or "").strip().lower() or osoby.login_z_nazwy(dane["nazwa"])
            blad = osoby.blad_loginu(login)
            if blad:
                self.add_error("login", blad)
            dane["login"] = login
        return dane


class PrzyznaniaForm(OsobaForm):
    """Zmiana przyznanych modułów i daty ważności osoby (bez nazwy i grupy)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        del self.fields["nazwa"]
        del self.fields["grupa"]
        self.fields.pop("login", None)


class HasloForm(NFForm):
    """Hasło osoby ustawiane przez właściciela (tylko z bazą). Hasło nigdy nie wraca do szablonu."""

    haslo = forms.CharField(
        label="Nowe hasło", max_length=128, strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}, render_value=False),
        help_text="Co najmniej 8 znaków, nie same cyfry i nic oczywistego.",
    )
    powtorz = forms.CharField(
        label="Powtórz hasło", max_length=128, strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}, render_value=False),
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean(self):
        from django.contrib.auth.password_validation import validate_password

        dane = super().clean()
        haslo = dane.get("haslo")
        if haslo and dane.get("powtorz") and haslo != dane["powtorz"]:
            self.add_error("powtorz", "Hasła nie są takie same.")
        elif haslo:
            try:
                validate_password(haslo, self.user)
            except forms.ValidationError as blad:
                self.add_error("haslo", blad)
        return dane


class KategoriaForm(NFForm):
    """Nowa albo zmieniana kategoria. Przy zmianie moduł zostaje ten sam."""

    modul = forms.ChoiceField(label="Moduł", choices=list(Kategoria.MODULY.items()))
    nazwa = forms.CharField(label="Nazwa", max_length=60)
    kolor = forms.ChoiceField(label="Kolor", choices=list(Kategoria.KOLORY.items()))

    def __init__(self, *args, kategoria=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.kategoria = kategoria
        if kategoria:
            del self.fields["modul"]

    def clean(self):
        from . import services

        dane = super().clean()
        modul = self.kategoria.modul if self.kategoria else dane.get("modul")
        nazwa = dane.get("nazwa", "").casefold()
        if modul and any(k.nazwa.casefold() == nazwa and k.id != getattr(self.kategoria, "id", None)
                         for k in services.get_categories(modul)):
            self.add_error("nazwa", "Taka kategoria już jest w tym module.")
        return dane
