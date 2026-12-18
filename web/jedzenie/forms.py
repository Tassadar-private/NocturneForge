from decimal import Decimal

from django import forms

from wspolne.forms import DateInput, NFForm

from . import mock

ZRODLA_MAKRO = [("skladniki", "z tabeli składników (kcal, B, T, W na 100 g)"), ("reczne", "wpisane ręcznie")]
TRYBY = [("calosc", "całą porcję (wszystkie składniki proporcjonalnie)"),
         ("wybrane", "wybrane składniki (np. więcej kurczaka = więcej białka)")]
PORY = [("śniadanie", "śniadanie"), ("obiad", "obiad"), ("kolacja", "kolacja"), ("przekąska", "przekąska")]

# zakresy suwaków (na porcję)
ZAKRESY = {"kcal": (0, 2000, 10), "bialko": (0, 200, 1), "tluszcz": (0, 150, 1), "wegle": (0, 300, 1)}


def _makro_pole(label, **kw):
    return forms.DecimalField(label=label, min_value=Decimal("0"), max_digits=7, decimal_places=1, **kw)


class SkladnikForm(forms.Form):
    produkt = forms.TypedChoiceField(label="Produkt", coerce=int, required=False)
    gramy = forms.DecimalField(label="Gramy", min_value=Decimal("1"), max_value=Decimal("5000"),
                               max_digits=6, decimal_places=1, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # TODO(backend): jedzenie.mock.get_products()
        self.fields["produkt"].choices = [("", "— wybierz —")] + [(p.id, p.nazwa) for p in mock.get_products()]

    def clean(self):
        d = super().clean()
        if d.get("produkt") and not d.get("gramy"):
            self.add_error("gramy", "Podaj gramaturę.")
        if d.get("gramy") and not d.get("produkt"):
            self.add_error("produkt", "Wybierz produkt.")
        return d


SkladnikiFormSet = forms.formset_factory(SkladnikForm, extra=0, min_num=1, max_num=40)


class PrzepisForm(NFForm):
    """Dodawanie przepisu. Składniki przychodzą w formsecie `skl` (przypięty jako self.skladniki)."""

    nazwa = forms.CharField(label="Nazwa", max_length=200)
    porcje = forms.IntegerField(label="Liczba porcji", min_value=1, max_value=50, initial=2)
    kroki = forms.CharField(label="Kroki", widget=forms.Textarea(attrs={"rows": 5}),
                            help_text="Jeden krok w linii.")
    zrodlo_makro = forms.ChoiceField(label="Skąd makro?", choices=ZRODLA_MAKRO, widget=forms.RadioSelect,
                                     initial="skladniki")
    udostepniony = forms.BooleanField(
        label="Udostępniony gościom", required=False,
        help_text="Osoby z przyznanym modułem Jedzenie zobaczą składniki i kroki (bez makro).",
    )
    kcal = _makro_pole("kcal (całość)", required=False)
    bialko = _makro_pole("Białko g (całość)", required=False)
    tluszcz = _makro_pole("Tłuszcz g (całość)", required=False)
    wegle = _makro_pole("Węglowodany g (całość)", required=False)

    fieldsets = [
        ("Przepis", ["nazwa", "porcje", "kroki", "udostepniony"]),
        ("Skąd makro?", ["zrodlo_makro"]),
        ("Makro wpisane ręcznie", ["kcal", "bialko", "tluszcz", "wegle"]),
    ]

    def __init__(self, *args, wiersze=3, **kwargs):
        super().__init__(*args, **kwargs)
        self.skladniki = SkladnikiFormSet(self.data if self.is_bound else None, prefix="skl",
                                          initial=None if self.is_bound else [{} for _ in range(wiersze)])

    def clean(self):
        d = super().clean()
        if not self.skladniki.is_valid():
            raise forms.ValidationError("Popraw składniki (produkt i gramatura w każdym wypełnionym wierszu).")
        wypelnione = [f.cleaned_data for f in self.skladniki.forms if f.cleaned_data.get("produkt")]
        if not wypelnione:
            raise forms.ValidationError("Dodaj co najmniej jeden składnik z gramaturą.")
        if d.get("zrodlo_makro") == "reczne":
            for pole in ("kcal", "bialko", "tluszcz", "wegle"):
                if d.get(pole) is None:
                    self.add_error(pole, "Przy makro wpisanym ręcznie podaj wszystkie wartości.")
        d["liczba_skladnikow"] = len(wypelnione)
        return d


class ZmianaMakroForm(NFForm):
    """Docelowe makro na porcję + tryb przeliczania. Te same pola dla podglądu (GET) i zapisu wersji (POST)."""

    kcal = _makro_pole("kcal na porcję")
    bialko = _makro_pole("Białko (g) na porcję")
    tluszcz = _makro_pole("Tłuszcz (g) na porcję")
    wegle = _makro_pole("Węglowodany (g) na porcję")
    tryb = forms.ChoiceField(label="Co przeliczać?", choices=TRYBY, widget=forms.RadioSelect, initial="calosc")
    wybrane = forms.TypedMultipleChoiceField(label="Wybrane składniki", coerce=int, required=False,
                                             widget=forms.CheckboxSelectMultiple)
    nazwa_wersji = forms.CharField(label="Nazwa wersji", max_length=120, required=False,
                                   help_text="Oryginał zostaje bez zmian.")

    def __init__(self, *args, przepis=None, **kwargs):
        super().__init__(*args, **kwargs)
        if przepis is not None:
            prod = {p.id: p.nazwa for p in mock.get_products()}
            self.fields["wybrane"].choices = [(s.id, f"{prod[s.produkt_id]} ({s.gramy} g)") for s in przepis.skladniki]
        for m in mock.MAKRA:
            self.fields[m].widget.attrs.update({"data-nf-para": f"suwak-{m}", "step": "0.1"})

    def clean(self):
        d = super().clean()
        if d.get("tryb") == "wybrane" and not d.get("wybrane"):
            self.add_error("wybrane", "Zaznacz co najmniej jeden składnik.")
        if all(not d.get(m) for m in ("kcal", "bialko", "tluszcz", "wegle") if m in d):
            raise forms.ValidationError("Ustaw co najmniej jedną wartość docelową.")
        return d

    def cel(self):
        d = self.cleaned_data
        return mock.Makro(d["kcal"], d["bialko"], d["tluszcz"], d["wegle"])


class ZapisWersjiForm(ZmianaMakroForm):
    def clean_nazwa_wersji(self):
        n = self.cleaned_data.get("nazwa_wersji", "").strip()
        if not n:
            raise forms.ValidationError("Nazwij wersję, np. „Więcej białka”.")
        return n


class PosilekForm(NFForm):
    dzien = forms.DateField(label="Dzień", widget=DateInput())
    pora = forms.ChoiceField(label="Pora", choices=PORY)
    przepis = forms.TypedChoiceField(label="Przepis", coerce=int, required=False, empty_value=None)
    nazwa = forms.CharField(label="Albo własna nazwa", max_length=200, required=False)
    porcje = forms.IntegerField(label="Porcje", min_value=1, max_value=20, initial=1)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["przepis"].choices = [("", "— bez przepisu —")] + [(p.id, p.nazwa) for p in mock.get_recipes()]

    def clean(self):
        d = super().clean()
        if not d.get("przepis") and not d.get("nazwa"):
            raise forms.ValidationError("Wybierz przepis albo wpisz nazwę posiłku.")
        return d


class PozycjaZakupowForm(NFForm):
    nazwa = forms.CharField(label="Produkt", max_length=200)
    ilosc = forms.CharField(label="Ilość", max_length=50, help_text="np. 2 l, 500 g, 3 szt.")


class OdhaczForm(NFForm):
    pozycja_id = forms.IntegerField(widget=forms.HiddenInput)
    kupione = forms.BooleanField(label="Kupione", required=False)
