"""Formularze panelu prezentowego (zapis: TODO(backend), patrz BACKEND_TODO.md)."""

from django import forms

from wspolne.forms import NFForm

from . import mock


class PomyslForm(NFForm):
    """Dodawanie i edycja pozycji listy życzeń (właściciel)."""

    fieldsets = [("Pozycja", ["nazwa", "kategoria", "priorytet"]), ("Cena", ["cena_od", "cena_do"]),
                 ("Dla kupujących", ["link", "notatka"])]

    nazwa = forms.CharField(label="Nazwa", max_length=200)
    kategoria = forms.ChoiceField(label="Kategoria", choices=[(k, k) for k in mock.KATEGORIE])
    priorytet = forms.TypedChoiceField(label="Priorytet", coerce=int, initial=2,
                                       choices=list(mock.PRIORYTETY.items()))
    cena_od = forms.DecimalField(label="Cena od (zł)", required=False, min_value=0, max_digits=10, decimal_places=2)
    cena_do = forms.DecimalField(label="Cena do (zł)", required=False, min_value=0, max_digits=10, decimal_places=2)
    link = forms.URLField(label="Link do sklepu", required=False, max_length=500,
                          help_text="Goście otworzą go w nowej karcie, bez przekazywania adresu tej strony.")
    notatka = forms.CharField(label="Wskazówka dla kupujących", required=False, max_length=500,
                              widget=forms.Textarea(attrs={"rows": 2}),
                              help_text="Widoczna dla gości (np. rozmiar, kolor, wersja).")

    def clean(self):
        dane = super().clean()
        od, do = dane.get("cena_od"), dane.get("cena_do")
        if od is not None and do is not None and od > do:
            self.add_error("cena_do", "Cena „do” nie może być niższa niż „od”.")
        return dane


class StatusForm(NFForm):
    status = forms.ChoiceField(label="Status", choices=list(mock.STATUSY.items()), widget=forms.RadioSelect,
                               help_text="Ukryta: goście jej nie widzą. Otrzymana: znika z listy gości.")


class OtrzymalemForm(NFForm):
    dokad = forms.ChoiceField(label="Przenieś do", widget=forms.RadioSelect, initial="magazyn", choices=[
        ("magazyn", "Magazyn (jako przedmiot)"),
        ("biblioteka", "Biblioteka (książka, film, gra)"),
        ("nigdzie", "Nigdzie — tylko oznacz jako otrzymane"),
    ])
    komu_podziekowac = forms.CharField(label="Komu podziękować", required=False, max_length=120,
                                       help_text="Wpisz sam(a) — panel nie zna kupujących.")
    przypomnij = forms.BooleanField(label="Przypomnij mi o podziękowaniu", required=False, initial=True)


class ZrodlaForm(NFForm):
    fieldsets = [("Źródła automatyczne", ["elektronika", "biblioteka"]),
                 ("„Tego już mam”", ["kategorie_magazynu"])]

    elektronika = forms.BooleanField(label="Elektronika → Do kupienia (pozycje „może być prezentem”)", required=False)
    biblioteka = forms.BooleanField(label="Biblioteka → pozycje ze statusem „chcę”", required=False)
    kategorie_magazynu = forms.MultipleChoiceField(
        label="Kategorie Magazynu widoczne dla gości", required=False, widget=forms.CheckboxSelectMultiple,
        help_text="Goście zobaczą tylko nazwy przedmiotów — bez lokalizacji i ilości.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from magazyn import mock as mag

        # TODO(backend): magazyn.mock.get_categories()
        self.fields["kategorie_magazynu"].choices = [(k, k) for k in mag.get_categories()]


class PreferencjeForm(NFForm):
    rozmiary = forms.CharField(label="Rozmiary", required=False, widget=forms.Textarea(attrs={"rows": 4}),
                               help_text="Jeden w linii, np. „buty: 44”.")
    ulubione_kolory = forms.CharField(label="Ulubione kolory", required=False, max_length=300,
                                      help_text="Po przecinku.")
    ulubione_marki = forms.CharField(label="Ulubione marki", required=False, max_length=300, help_text="Po przecinku.")
    czego_nie_kupowac = forms.CharField(label="Czego nie kupować", required=False,
                                        widget=forms.Textarea(attrs={"rows": 3}), help_text="Jedno w linii.")

    def clean_rozmiary(self):
        wynik = {}
        for nr, linia in enumerate(self.cleaned_data.get("rozmiary", "").splitlines(), 1):
            if not linia.strip():
                continue
            co, sep, rozmiar = linia.partition(":")
            if not sep or not co.strip() or not rozmiar.strip():
                raise forms.ValidationError(f"Linia {nr}: użyj formatu „co: rozmiar”.")
            wynik[co.strip()] = rozmiar.strip()
        return wynik


class LinkForm(NFForm):
    etykieta = forms.CharField(label="Etykieta", max_length=80, help_text="Np. „Rodzina — święta”. Widzisz ją tylko Ty.")
    waznosc_dni = forms.IntegerField(label="Ważność (dni)", min_value=1, max_value=365, initial=30)


class PotwierdzForm(NFForm):
    potwierdz = forms.BooleanField(label="Tak, potwierdzam", required=True)


class KupujeForm(NFForm):
    nick = forms.CharField(label="Twój nick (opcjonalnie)", required=False, max_length=40,
                           help_text="Nie pokazujemy go nikomu — ani solenizantowi, ani innym gościom.")
    potwierdz = forms.BooleanField(label="Kupuję to — zarezerwuj dla mnie", required=True)


class NieWiemForm(NFForm):
    budzet = forms.DecimalField(label="Budżet (zł)", min_value=0, max_digits=10, decimal_places=0)
    okazja = forms.ChoiceField(label="Okazja", required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # TODO(backend): prezenty.mock.get_occasions()
        self.fields["okazja"].choices = [("", "dowolna")] + [(o.nazwa, o.nazwa) for o in mock.get_occasions()]


class FiltrGosciaForm(forms.Form):
    kategoria = forms.ChoiceField(label="Kategoria", required=False)
    budzet = forms.DecimalField(label="Budżet do (zł)", required=False, min_value=0, max_digits=10, decimal_places=0)

    def __init__(self, *args, kategorie=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["kategoria"].choices = [("", "wszystkie")] + [(k, k) for k in kategorie]
