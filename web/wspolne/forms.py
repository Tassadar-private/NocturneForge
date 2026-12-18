"""Bazowe elementy formularzy NocturneForge."""

from django import forms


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
    """Logowanie na lokalne konto (wspolne/konto.py). Hasło nigdy nie wraca do szablonu
    (render_value=False). TODO(backend): konta Django + limit prób."""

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
            wybory.append((f"gosc:{o.id}", f"Gość: {o.nazwa} ({o.grupa}){dop}"))
        wybory += [("gosc", "Gość bez przyznanych modułów"), ("anonim", "Anonim (niezalogowany)")]
        self.fields["widok"].choices = wybory


class OsobaForm(NFForm):
    """Dodanie osoby z dostępem (dialog na ekranie „Dostępy”)."""

    nazwa = forms.CharField(label="Imię lub nick", max_length=80)
    grupa = forms.ChoiceField(label="Grupa", choices=[("rodzina", "rodzina"), ("znajomi", "znajomi")])
    moduly = forms.MultipleChoiceField(
        label="Dodatkowe moduły", required=False, widget=forms.CheckboxSelectMultiple,
        help_text="Tylko moduły z gotowym widokiem gościa. Prezenty i Kalendarz każdy gość widzi zawsze.",
    )
    wazne_do = forms.DateField(label="Ważne do", required=False, widget=DateInput,
                               help_text="Puste = bezterminowo.")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from .dostep import DO_PRZYZNANIA
        from .nav import MODULY_PO_APP

        self.fields["moduly"].choices = sorted(
            ((app, MODULY_PO_APP[app].nazwa) for app in DO_PRZYZNANIA if app in MODULY_PO_APP),
            key=lambda w: w[1],
        )


class PrzyznaniaForm(OsobaForm):
    """Zmiana przyznanych modułów i daty ważności osoby (bez nazwy i grupy)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        del self.fields["nazwa"]
        del self.fields["grupa"]
