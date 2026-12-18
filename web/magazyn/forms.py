"""Formularze magazynu."""

from __future__ import annotations

from decimal import Decimal

from django import forms
from django.utils import timezone

from wspolne import mock as wspolne_mock
from wspolne.forms import DateInput, NFForm

from . import mock

DOZWOLONE_DOKUMENTY = (".pdf", ".jpg", ".jpeg", ".png", ".heic")
DOZWOLONE_ZDJECIA = (".jpg", ".jpeg", ".png", ".heic", ".webp")
MAKS_MB = 10


def _sprawdz_plik(plik, rozszerzenia):
    if not plik:
        return plik
    if not plik.name.lower().endswith(rozszerzenia):
        raise forms.ValidationError(f"Niedozwolony typ pliku: {plik.name}.")
    if plik.size > MAKS_MB * 1024 * 1024:
        raise forms.ValidationError(f"Plik {plik.name} jest większy niż {MAKS_MB} MB.")
    return plik


def _lokalizacje_choices():
    # TODO(backend): lokalizacje z magazyn.mock.get_locations()
    return [("", "— wybierz —")] + [(l.id, wspolne_mock.sciezka_lokalizacji(l.id)) for l in mock.get_locations()
                                     if l.poziom in ("szafa", "polka")]


def _przedmioty_choices(tylko=None):
    przedmioty = tylko if tylko is not None else mock.get_items()
    return [("", "— wybierz —")] + [(p.id, p.nazwa) for p in przedmioty]


def _kontakty_choices():
    # TODO(backend): kontakty z wspolne.mock.get_contacts()
    return [("", "— wybierz —")] + [(k.id, f"{k.imie} {k.nazwisko[:1]}.") for k in wspolne_mock.get_contacts()]


class LokalizacjaPola(NFForm):
    lokalizacja = forms.TypedChoiceField(label="Lokalizacja", coerce=int, required=False, empty_value=None)
    kod_polki = forms.CharField(label="lub kod QR półki", required=False, max_length=50,
                                help_text="Np. QR-SP-1 (skan aparatem w telefonie).")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["lokalizacja"].choices = _lokalizacje_choices()

    def clean(self):
        dane = super().clean()
        kod = (dane.get("kod_polki") or "").strip().upper()
        if kod:
            lok = next((l for l in mock.get_locations() if l.kod_qr.upper() == kod), None)
            if not lok:
                self.add_error("kod_polki", "Nie ma półki o takim kodzie.")
            else:
                dane["lokalizacja"] = lok.id
        if not dane.get("lokalizacja") and not self.errors.get("kod_polki"):
            self.add_error("lokalizacja", "Wybierz lokalizację albo podaj kod półki.")
        return dane


class PartiaForm(LokalizacjaPola):
    """Nowa partia → lokalizacja → Gwarancja? → dokumenty → zapis + ruch w historii."""

    ilosc = forms.DecimalField(label="Ilość", min_value=Decimal("0.01"), max_digits=10, decimal_places=2)
    data_waznosci = forms.DateField(label="Data ważności", required=False, widget=DateInput())
    cena = forms.DecimalField(label="Cena za sztukę (zł)", required=False, min_value=0, max_digits=10, decimal_places=2)
    gwarancja = forms.ChoiceField(label="Gwarancja?", choices=[("nie", "nie"), ("tak", "tak")], initial="nie",
                                  widget=forms.RadioSelect)
    paragon = forms.FileField(label="Paragon / faktura", required=False, help_text="PDF, JPG, PNG do 10 MB.")
    nr_seryjny = forms.CharField(label="Numer seryjny", required=False, max_length=100)
    koniec_producenta = forms.DateField(label="Gwarancja producenta do", required=False, widget=DateInput())
    koniec_sklepu = forms.DateField(label="Reklamacja w sklepie do", required=False, widget=DateInput())

    fieldsets = [
        ("Nowa partia", ["ilosc", "data_waznosci", "cena"]),
        ("Lokalizacja", ["lokalizacja", "kod_polki"]),
        ("Gwarancja", ["gwarancja", "paragon", "nr_seryjny", "koniec_producenta", "koniec_sklepu"]),
    ]

    def clean_paragon(self):
        return _sprawdz_plik(self.cleaned_data.get("paragon"), DOZWOLONE_DOKUMENTY)

    def clean(self):
        dane = super().clean()
        if dane.get("data_waznosci") and dane["data_waznosci"] < timezone.localdate():
            self.add_error("data_waznosci", "Data ważności jest w przeszłości.")
        if dane.get("gwarancja") == "tak" and not (dane.get("koniec_producenta") or dane.get("koniec_sklepu")):
            self.add_error("koniec_producenta", "Podaj co najmniej jeden termin ochrony.")
        return dane


class NowyPrzedmiotForm(PartiaForm):
    nazwa = forms.CharField(label="Nazwa", max_length=200)
    kategoria = forms.ChoiceField(label="Kategoria")
    zdjecie = forms.FileField(label="Zdjęcie", required=False, help_text="JPG, PNG, HEIC, WEBP do 10 MB.")
    minimum = forms.DecimalField(label="Minimum (alert, lista zakupów)", min_value=0, initial=0, max_digits=10,
                                 decimal_places=2, required=False)
    ean = forms.CharField(label="EAN", required=False, max_length=14)

    fieldsets = [("Nowy przedmiot", ["nazwa", "kategoria", "zdjecie", "minimum", "ean"])] + PartiaForm.fieldsets

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # TODO(backend): kategorie z magazyn.mock.get_categories()
        self.fields["kategoria"].choices = [(k, k) for k in mock.get_categories()]

    def clean_zdjecie(self):
        return _sprawdz_plik(self.cleaned_data.get("zdjecie"), DOZWOLONE_ZDJECIA)

    def clean_ean(self):
        ean = (self.cleaned_data.get("ean") or "").strip()
        if ean and (not ean.isdigit() or len(ean) not in (8, 12, 13, 14)):
            raise forms.ValidationError("EAN to 8, 12, 13 lub 14 cyfr.")
        return ean


class SzukajNazwyForm(NFForm):
    nazwa = forms.CharField(label="Nazwa przedmiotu", max_length=200)


class LinkForm(NFForm):
    url = forms.URLField(label="Link do produktu", help_text="Backend pobierze nazwę, zdjęcie, cenę i EAN.")


class ParagonForm(NFForm):
    zdjecie = forms.FileField(label="Zdjęcie paragonu", help_text="JPG, PNG, HEIC, PDF do 10 MB.")

    def clean_zdjecie(self):
        return _sprawdz_plik(self.cleaned_data.get("zdjecie"), DOZWOLONE_ZDJECIA + (".pdf",))


class UsunForm(NFForm):
    """Usuwanie: partia → ilość → powód (+ dlaczego / komu i za ile / korekta)."""

    partia = forms.TypedChoiceField(label="Partia", coerce=int, help_text="Domyślnie najkrótsza data ważności.")
    calosc = forms.ChoiceField(label="Ilość", choices=[("calosc", "całość partii"), ("czesc", "część")],
                               initial="calosc", widget=forms.RadioSelect)
    ilosc = forms.DecimalField(label="Ile (przy części)", required=False, min_value=Decimal("0.01"),
                               max_digits=10, decimal_places=2)
    powod = forms.ChoiceField(label="Powód", choices=list(mock.POWODY_USUNIECIA.items()), widget=forms.RadioSelect)
    dlaczego = forms.ChoiceField(label="Dlaczego wyrzucone", required=False,
                                 choices=[("", "—"), ("przeterminowane", "przeterminowane"), ("zepsute", "zepsute"),
                                          ("inne", "inne")])
    komu = forms.TypedChoiceField(label="Komu (opcjonalnie)", coerce=int, required=False, empty_value=None)
    kwota = forms.DecimalField(label="Za ile (zł, opcjonalnie)", required=False, min_value=0, max_digits=10,
                               decimal_places=2)
    notatka = forms.CharField(label="Notatka", required=False, max_length=500, widget=forms.Textarea(attrs={"rows": 2}))

    fieldsets = [
        ("Co i ile", ["partia", "calosc", "ilosc"]),
        ("Powód", ["powod", "dlaczego", "komu", "kwota", "notatka"]),
    ]

    def __init__(self, *args, przedmiot: mock.Przedmiot, **kwargs):
        super().__init__(*args, **kwargs)
        self.przedmiot = przedmiot
        partie = sorted([p for p in przedmiot.partie if p.ilosc > 0],
                        key=lambda p: (p.data_waznosci is None, p.data_waznosci or timezone.localdate()))
        self.fields["partia"].choices = [
            (p.id, f"{p.ilosc} {przedmiot.jednostka}" + (f", ważne do {p.data_waznosci:%d.%m.%Y}" if p.data_waznosci else ""))
            for p in partie
        ]
        if partie:
            self.fields["partia"].initial = partie[0].id
        if len(partie) <= 1:
            self.fields["partia"].widget = forms.HiddenInput()
        self.fields["komu"].choices = _kontakty_choices()

    def clean(self):
        dane = super().clean()
        partia = next((p for p in self.przedmiot.partie if p.id == dane.get("partia")), None)
        if dane.get("calosc") == "czesc":
            if not dane.get("ilosc"):
                self.add_error("ilosc", "Podaj ilość.")
            elif partia and dane["ilosc"] > partia.ilosc:
                self.add_error("ilosc", f"W partii jest tylko {partia.ilosc} {self.przedmiot.jednostka}.")
        if dane.get("powod") == "wyrzucenie" and not dane.get("dlaczego"):
            self.add_error("dlaczego", "Wybierz, dlaczego wyrzucasz.")
        return dane


class PrzeniesForm(LokalizacjaPola):
    notatka = forms.CharField(label="Notatka", required=False, max_length=300)


class WypozyczenieForm(NFForm):
    """Nowe wypożyczenie. Kierunek ustala widok (ode_mnie / od_kogos)."""

    przedmiot = forms.TypedChoiceField(label="Co (z magazynu)", coerce=int, required=False, empty_value=None)
    kod = forms.CharField(label="lub kod QR / EAN", required=False, max_length=50)
    nazwa = forms.CharField(label="Co (nazwa)", required=False, max_length=200)
    zdjecie = forms.FileField(label="Zdjęcie rzeczy", required=False)
    do_magazynu = forms.BooleanField(label="Dodaj też do magazynu (na czas wypożyczenia)", required=False)
    kontakt = forms.TypedChoiceField(label="Osoba", coerce=int)
    termin_zwrotu = forms.DateField(label="Data zwrotu", widget=DateInput())
    przypominaj_co_dni = forms.IntegerField(label="Przypominaj co (dni)", min_value=1, max_value=60, initial=7)
    zdjecie_stanu = forms.FileField(label="Stan przy wydaniu: zdjęcie", required=False)
    stan = forms.CharField(label="Stan przy wydaniu: notatka", required=False, max_length=500,
                           widget=forms.Textarea(attrs={"rows": 2}))

    def __init__(self, *args, kierunek: str = "ode_mnie", **kwargs):
        super().__init__(*args, **kwargs)
        self.kierunek = kierunek
        self.fields["kontakt"].choices = _kontakty_choices()
        self.fields["przedmiot"].choices = _przedmioty_choices()
        if kierunek == "ode_mnie":
            self.fields["kontakt"].label = "Komu"
            for n in ("nazwa", "zdjecie", "do_magazynu"):
                del self.fields[n]
            self.fieldsets = [("Co", ["przedmiot", "kod"]), ("Komu", ["kontakt"]),
                              ("Termin i przypomnienia", ["termin_zwrotu", "przypominaj_co_dni"]),
                              ("Stan przy wydaniu", ["zdjecie_stanu", "stan"])]
        else:
            self.fields["kontakt"].label = "Od kogo / komu oddać"
            for n in ("przedmiot", "kod"):
                del self.fields[n]
            self.fields["nazwa"].required = True
            self.fieldsets = [("Co", ["nazwa", "zdjecie", "do_magazynu"]), ("Od kogo", ["kontakt"]),
                              ("Termin i przypomnienia", ["termin_zwrotu", "przypominaj_co_dni"]),
                              ("Stan przy otrzymaniu", ["zdjecie_stanu", "stan"])]

    def clean_zdjecie(self):
        return _sprawdz_plik(self.cleaned_data.get("zdjecie"), DOZWOLONE_ZDJECIA)

    def clean_zdjecie_stanu(self):
        return _sprawdz_plik(self.cleaned_data.get("zdjecie_stanu"), DOZWOLONE_ZDJECIA)

    def clean_termin_zwrotu(self):
        d = self.cleaned_data["termin_zwrotu"]
        if d <= timezone.localdate():
            raise forms.ValidationError("Data zwrotu musi być w przyszłości.")
        return d

    def clean(self):
        dane = super().clean()
        if self.kierunek == "ode_mnie":
            pid = dane.get("przedmiot")
            kod = (dane.get("kod") or "").strip()
            if kod and not pid:
                znalezione = mock.find_by_code(kod)
                if len(znalezione) == 1:
                    pid = dane["przedmiot"] = znalezione[0].id
                else:
                    self.add_error("kod", "Kod nie wskazuje jednego przedmiotu.")
            if not pid and not self.errors.get("kod"):
                self.add_error("przedmiot", "Wybierz przedmiot albo podaj kod.")
            # TODO(backend): magazyn.mock.is_item_available(przedmiot_id)
            elif pid and not mock.is_item_available(pid):
                self.add_error("przedmiot", "Ta rzecz jest niedostępna (wypożyczona albo ilość 0).")
        return dane


class ZwrotForm(NFForm):
    zdjecie = forms.FileField(label="Stan przy zwrocie: zdjęcie", required=False)
    uwagi = forms.CharField(label="Uwagi", required=False, max_length=500, widget=forms.Textarea(attrs={"rows": 3}))
    stan_ok = forms.BooleanField(label="Rzecz w porządku, wraca na miejsce", required=False, initial=True)

    def clean_zdjecie(self):
        return _sprawdz_plik(self.cleaned_data.get("zdjecie"), DOZWOLONE_ZDJECIA)

    def clean(self):
        dane = super().clean()
        if not dane.get("stan_ok") and not dane.get("uwagi"):
            self.add_error("uwagi", "Opisz, co jest nie tak.")
        return dane


class PrzedluzForm(NFForm):
    nowa_data = forms.DateField(label="Nowa data zwrotu", widget=DateInput(),
                                help_text="Przypomnienia zostaną przeliczone.")

    def __init__(self, *args, obecny_termin=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.obecny_termin = obecny_termin

    def clean_nowa_data(self):
        d = self.cleaned_data["nowa_data"]
        if self.obecny_termin and d <= self.obecny_termin:
            raise forms.ValidationError(f"Nowa data musi być po obecnym terminie ({self.obecny_termin:%d.%m.%Y}).")
        if d <= timezone.localdate():
            raise forms.ValidationError("Nowa data musi być w przyszłości.")
        return d


class GwarancjaForm(NFForm):
    przedmiot = forms.TypedChoiceField(label="Rzecz", coerce=int)
    dokument = forms.FileField(label="Paragon / faktura PDF", required=False)
    nr_seryjny = forms.CharField(label="Numer seryjny", required=False, max_length=100)
    koniec_producenta = forms.DateField(label="Gwarancja producenta do", required=False, widget=DateInput())
    koniec_sklepu = forms.DateField(label="Reklamacja w sklepie do", required=False, widget=DateInput())
    przypomnienie_dni = forms.IntegerField(label="Przypomnij (dni przed końcem)", min_value=1, max_value=365, initial=30)

    fieldsets = [
        ("Rzecz", ["przedmiot"]),
        ("Dokumenty", ["dokument", "nr_seryjny"]),
        ("Terminy", ["koniec_producenta", "koniec_sklepu"]),
        ("Przypomnienia", ["przypomnienie_dni"]),
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["przedmiot"].choices = _przedmioty_choices()

    def clean_dokument(self):
        return _sprawdz_plik(self.cleaned_data.get("dokument"), DOZWOLONE_DOKUMENTY)

    def clean(self):
        dane = super().clean()
        if not (dane.get("koniec_producenta") or dane.get("koniec_sklepu")):
            self.add_error("koniec_producenta", "Podaj co najmniej jeden termin ochrony.")
        return dane


class ReklamacjaForm(NFForm):
    gwarancja = forms.TypedChoiceField(label="Rzecz (tylko z ważną ochroną)", coerce=int)
    opis = forms.CharField(label="Usterka", max_length=1000, widget=forms.Textarea(attrs={"rows": 3}))
    gdzie = forms.CharField(label="Gdzie zgłoszono", max_length=200, help_text="Sklep, serwis producenta…")
    data = forms.DateField(label="Data zgłoszenia", widget=DateInput())
    nr_zgloszenia = forms.CharField(label="Numer zgłoszenia", required=False, max_length=100)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # TODO(backend): tylko gwarancje z ważną ochroną — magazyn.mock.get_warranties()
        self.fields["gwarancja"].choices = [("", "— wybierz —")] + [(g.id, g.nazwa) for g in mock.get_warranties()]
        self.fields["data"].initial = timezone.localdate()

    def clean_data(self):
        d = self.cleaned_data["data"]
        if d > timezone.localdate():
            raise forms.ValidationError("Data zgłoszenia nie może być w przyszłości.")
        return d


class StatusReklamacjiForm(NFForm):
    status = forms.ChoiceField(label="Status", choices=list(mock.STATUSY_REKLAMACJI.items()), widget=forms.RadioSelect)
    notatka = forms.CharField(label="Notatka / dalsze kroki", required=False, max_length=1000,
                              widget=forms.Textarea(attrs={"rows": 3}))
    nowy_koniec_gwarancji = forms.DateField(label="Nowy koniec gwarancji (po naprawie / wymianie)", required=False,
                                            widget=DateInput())
    przypomnij_po_dniach = forms.IntegerField(label="Przypomnij, gdy brak odpowiedzi (dni)", required=False,
                                              min_value=1, max_value=60, initial=14)

    def clean(self):
        dane = super().clean()
        if dane.get("status") == "odrzucone" and not dane.get("notatka"):
            self.add_error("notatka", "Przy odrzuceniu zapisz notatkę i dalsze kroki.")
        return dane
