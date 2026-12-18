from decimal import Decimal

from django import forms
from django.utils import timezone

from wspolne import mock as wspolne_mock
from wspolne.forms import DateInput, NFForm

STATUSY_USTERKI = [("zgloszone", "zgłoszone"), ("w_naprawie", "w naprawie"), ("zrobione", "zrobione")]
DOZWOLONE_ZDJECIA = (".jpg", ".jpeg", ".png", ".heic", ".pdf")


def _kwota(**kw):
    return forms.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"), **kw)


class UsterkaForm(NFForm):
    mieszkanie = forms.TypedChoiceField(label="Mieszkanie", coerce=int)
    opis = forms.CharField(label="Opis usterki", widget=forms.Textarea(attrs={"rows": 3}), max_length=1000)
    data = forms.DateField(label="Data zgłoszenia", widget=DateInput())
    zdjecie = forms.FileField(label="Zdjęcie", required=False, help_text="JPG, PNG, HEIC lub PDF, do 10 MB.")
    od_najemcy = forms.BooleanField(label="Zgłoszone przez najemcę", required=False)

    def __init__(self, *args, mieszkania=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["mieszkanie"].choices = [(m.id, m.nazwa) for m in mieszkania]

    def clean_data(self):
        d = self.cleaned_data["data"]
        if d > timezone.localdate():
            raise forms.ValidationError("Data zgłoszenia nie może być w przyszłości.")
        return d

    def clean_zdjecie(self):
        z = self.cleaned_data.get("zdjecie")
        if z:
            if not z.name.lower().endswith(DOZWOLONE_ZDJECIA):
                raise forms.ValidationError("Niedozwolony typ pliku.")
            if z.size > 10 * 1024 * 1024:
                raise forms.ValidationError("Plik większy niż 10 MB.")
        return z


class StatusUsterkiForm(NFForm):
    """Zgłoszenie → w naprawie (kto, koszt) → zrobione."""

    status = forms.ChoiceField(label="Status", choices=STATUSY_USTERKI, widget=forms.RadioSelect)
    kto_naprawia = forms.CharField(label="Kto naprawia", required=False, max_length=200)
    koszt = _kwota(label="Koszt (zł)", required=False, help_text="Trafi do Finansów.")

    def clean(self):
        d = super().clean()
        if d.get("status") == "w_naprawie" and not d.get("kto_naprawia"):
            self.add_error("kto_naprawia", "Podaj, kto naprawia.")
        if d.get("status") == "zrobione" and d.get("koszt") is None:
            self.add_error("koszt", "Podaj koszt naprawy (0, jeśli bez kosztów).")
        return d


class NajemForm(NFForm):
    najemca = forms.TypedChoiceField(label="Najemca", coerce=int, help_text="Z kontaktów; tylko potrzebne dane.")
    czynsz = _kwota(label="Czynsz miesięczny (zł)")
    dzien_platnosci = forms.IntegerField(label="Dzień płatności", min_value=1, max_value=28)
    kaucja = _kwota(label="Kaucja (zł)")
    od = forms.DateField(label="Umowa od", widget=DateInput())
    do = forms.DateField(label="Umowa do", widget=DateInput())
    protokol = forms.FileField(label="Protokół zdawczo-odbiorczy", required=False)

    fieldsets = [
        ("Najemca", ["najemca"]),
        ("Czynsz", ["czynsz", "dzien_platnosci", "kaucja"]),
        ("Umowa", ["od", "do", "protokol"]),
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # TODO(backend): kontakty z rolą „najemca” — wspolne.mock.get_contacts("najemca")
        self.fields["najemca"].choices = [(k.id, f"{k.imie} {k.nazwisko[:1]}.") for k in wspolne_mock.get_contacts("najemca")]

    def clean(self):
        d = super().clean()
        if d.get("od") and d.get("do") and d["do"] <= d["od"]:
            self.add_error("do", "Koniec umowy musi być po jej początku.")
        if d.get("czynsz") and d.get("kaucja") and d["kaucja"] > d["czynsz"] * 3:
            self.add_error("kaucja", "Kaucja nie powinna przekraczać trzykrotności czynszu.")
        return d


class OgloszenieForm(NFForm):
    portal = forms.CharField(label="Portal / miejsce ogłoszenia", max_length=200)
    cena = _kwota(label="Cena najmu (zł / mies.)")
    opis = forms.CharField(label="Treść ogłoszenia", widget=forms.Textarea(attrs={"rows": 4}), max_length=3000)
    ogladanie = forms.DateField(label="Najbliższe oglądanie", required=False, widget=DateInput())


class PrzypomnienieNajemcyForm(NFForm):
    kanal = forms.ChoiceField(label="Kanał", choices=[("sms", "SMS"), ("email", "e-mail")], widget=forms.RadioSelect, initial="sms")
    tresc = forms.CharField(label="Treść", widget=forms.Textarea(attrs={"rows": 3}), max_length=500,
                            help_text="Bez danych wrażliwych; kwota i miesiąc wystarczą.")


class AnalizaForm(NFForm):
    """Kalkulator opłacalności (podgląd na żywo)."""

    cena = _kwota(label="Cena zakupu (zł)")
    metraz = forms.DecimalField(label="Metraż (m²)", max_digits=6, decimal_places=1, min_value=Decimal("5"))
    czynsz_rynkowy = _kwota(label="Czynsz rynkowy (zł / mies.)")
    koszty_miesieczne = _kwota(label="Koszty właściciela (zł / mies.)")
    miesiace_najmu = forms.IntegerField(label="Miesięcy najmu w roku", min_value=1, max_value=12, initial=11,
                                        help_text="Uwzględnia pustostan.")


class OgledzinyForm(NFForm):
    data = forms.DateField(label="Data oględzin", widget=DateInput())
    stan = forms.ChoiceField(label="Stan techniczny", choices=[("dobry", "dobry"), ("do odświeżenia", "do odświeżenia"), ("do remontu", "do remontu")])
    ksiega_ok = forms.BooleanField(label="Księga wieczysta sprawdzona, bez obciążeń", required=False)
    wspolnota_ok = forms.BooleanField(label="Wspólnota: brak zaległości i planowanych dużych remontów", required=False)
    notatki = forms.CharField(label="Notatki", required=False, widget=forms.Textarea(attrs={"rows": 3}))
    decyzja = forms.ChoiceField(label="Decyzja", choices=[("kupuje", "przechodzę do zakupu"), ("odrzucam", "odrzucam")], widget=forms.RadioSelect)

    def clean(self):
        d = super().clean()
        if d.get("decyzja") == "kupuje" and not (d.get("ksiega_ok") and d.get("wspolnota_ok")):
            raise forms.ValidationError("Przed zakupem sprawdź księgę wieczystą i wspólnotę.")
        return d


class ZakupForm(NFForm):
    cena_koncowa = _kwota(label="Cena końcowa (zł)")
    finansowanie = forms.ChoiceField(label="Finansowanie", choices=[("gotowka", "gotówka"), ("kredyt", "kredyt"), ("mieszane", "mieszane")])
    wklad_wlasny = _kwota(label="Wkład własny (zł)", required=False)
    notariusz = forms.CharField(label="Notariusz", max_length=200)
    termin_aktu = forms.DateField(label="Termin aktu", widget=DateInput())

    def clean(self):
        d = super().clean()
        if d.get("finansowanie") in ("kredyt", "mieszane") and not d.get("wklad_wlasny"):
            self.add_error("wklad_wlasny", "Podaj wkład własny przy kredycie.")
        if d.get("termin_aktu") and d["termin_aktu"] < timezone.localdate():
            self.add_error("termin_aktu", "Termin aktu nie może być w przeszłości.")
        return d


class OdrzucForm(NFForm):
    powod = forms.CharField(label="Powód odrzucenia", widget=forms.Textarea(attrs={"rows": 3}), max_length=500)


class EtapForm(NFForm):
    nazwa = forms.CharField(label="Etap", max_length=200)
    wykonawca = forms.CharField(label="Wykonawca", max_length=200, required=False)
    koszt_plan = _kwota(label="Koszt planowany (zł)")
    odbior = forms.DateField(label="Planowany odbiór", required=False, widget=DateInput())
