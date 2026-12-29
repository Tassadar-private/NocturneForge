"""Formularze kalendarza. Walidacja pól i „Weryfikacja i walidacja: czas, strefa, duplikaty”."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django import forms
from django.utils import timezone

from wspolne.forms import DateInput, DateTimeInput, MultipleFileField, NFForm, TimeInput

from . import mock

STREFY = [
    ("Europe/Warsaw", "Europe/Warsaw (domyślna)"),
    ("Europe/London", "Europe/London"),
    ("UTC", "UTC"),
    ("America/New_York", "America/New_York"),
    ("Asia/Tokyo", "Asia/Tokyo"),
]
PRZYPOMNIENIA = [
    ("10", "10 min przed"),
    ("60", "1 h przed"),
    ("1440", "1 dzień przed"),
    ("10080", "1 tydzień przed"),
]
STATUSY = [("potwierdzone", "potwierdzone"), ("wstepne", "wstępne (nie blokuje terminu)")]
CZESTOTLIWOSCI = [
    ("codziennie", "codziennie"),
    ("co_tydzien", "co tydzień"),
    ("co_miesiac", "co miesiąc"),
    ("co_rok", "co rok"),
    ("dni_robocze", "w dni robocze (pn–pt)"),
    ("co_2_tygodnie", "co 2 tygodnie"),
    ("co_kwartal", "co kwartał"),
    ("co_pol_roku", "co pół roku"),
]
# Skróty z listy zapisujemy jako zwykłą regułę: (częstotliwość, mnożnik interwału).
SKROTY = {
    "dni_robocze": ("co_tydzien", 1),
    "co_2_tygodnie": ("co_tydzien", 2),
    "co_kwartal": ("co_miesiac", 3),
    "co_pol_roku": ("co_miesiac", 6),
}
DNI = [(str(i), n) for i, n in enumerate(["poniedziałek", "wtorek", "środa", "czwartek", "piątek", "sobota", "niedziela"])]
KONIEC_TYP = [("nigdy", "nigdy"), ("data", "w dniu"), ("liczba", "po liczbie powtórzeń")]
DOZWOLONE_PLIKI = (".pdf", ".jpg", ".jpeg", ".png", ".heic", ".txt", ".ics", ".docx")
MAKS_PLIK_MB = 10


def _strefa(nazwa: str) -> ZoneInfo:
    try:
        return ZoneInfo(nazwa)
    except (ZoneInfoNotFoundError, ValueError):
        raise forms.ValidationError("Nieznana strefa czasowa.")


def regula_z_danych(d: dict) -> mock.RegulaPowtarzania:
    """Reguła z cleaned_data (formularz okresowego, podgląd reguły, wolne terminy)."""
    czestotliwosc, mnoznik = SKROTY.get(d["czestotliwosc"], (d["czestotliwosc"], 1))
    dni = list(d.get("dni_tygodnia") or []) if czestotliwosc == "co_tydzien" else []
    if d["czestotliwosc"] == "dni_robocze":
        dni = [0, 1, 2, 3, 4]
    return mock.RegulaPowtarzania(czestotliwosc, (d.get("interwal") or 1) * mnoznik, dni,
                                  d.get("koniec_typ") or "nigdy", d.get("koniec_data"), d.get("liczba_wystapien"))


def _aware(dt: datetime, strefa: str) -> datetime:
    return timezone.make_aware(dt.replace(tzinfo=None), _strefa(strefa))


class WspolnyFormularz(NFForm):
    """„Wspólny formularz: pliki, przypomnienia, kategoria, kalendarz” — część każdego rodzaju."""

    kategoria = forms.TypedChoiceField(label="Kategoria", coerce=int)
    kalendarz = forms.TypedChoiceField(label="Kalendarz", coerce=int)
    przypomnienia = forms.MultipleChoiceField(
        label="Przypomnienia", choices=PRZYPOMNIENIA, required=False, widget=forms.CheckboxSelectMultiple
    )
    pliki = MultipleFileField(
        label="Pliki", required=False,
        help_text=f"PDF, JPG, PNG, TXT, ICS, DOCX; do {MAKS_PLIK_MB} MB każdy.",
    )
    opis = forms.CharField(label="Opis", required=False, widget=forms.Textarea(attrs={"rows": 3}), max_length=2000)
    status = forms.ChoiceField(label="Status", choices=STATUSY, initial="potwierdzone")
    udostepnione = forms.BooleanField(
        label="Udostępnione gościom", required=False,
        help_text="Goście zobaczą tylko tytuł i czas. Bez opisu, plików i kategorii.",
    )
    # Ukryte: id edytowanego wydarzenia (pomijane przy konfliktach i duplikatach).
    edytowane_id = forms.CharField(required=False, widget=forms.HiddenInput)

    wspolne_pola = ["kategoria", "kalendarz", "przypomnienia", "pliki", "opis", "status", "udostepnione"]
    rodzaj = ""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # TODO(backend): kategorie i kalendarze z kalendarz.mock.get_categories() / get_calendars().
        self.fields["kategoria"].choices = [(k.id, k.nazwa) for k in mock.get_categories()]
        self.fields["kalendarz"].choices = [(k.id, k.nazwa) for k in mock.get_calendars()]
        self.fields["kalendarz"].initial = 1

    def clean_pliki(self):
        pliki = self.cleaned_data.get("pliki") or []
        for p in pliki:
            if not p.name.lower().endswith(DOZWOLONE_PLIKI):
                raise forms.ValidationError(f"Niedozwolony typ pliku: {p.name}.")
            if p.size > MAKS_PLIK_MB * 1024 * 1024:
                raise forms.ValidationError(f"Plik {p.name} jest większy niż {MAKS_PLIK_MB} MB.")
        return pliki

    def termin(self) -> tuple[datetime, datetime]:
        """(start, koniec) jako aware datetime — po is_valid()."""
        raise NotImplementedError

    @classmethod
    def dane_z_terminem(cls, dane, start: datetime, koniec: datetime):
        """Kopia danych POST z nowym terminem (opcja „Przesuń” w oknie konfliktu)."""
        raise NotImplementedError

    @classmethod
    def dane_z_propozycja(cls, dane, propozycja: mock.WolnyTermin):
        return cls.dane_z_terminem(dane, propozycja.start, propozycja.koniec)

    def _sprawdz_duplikaty(self):
        """Weryfikacja: ten sam tytuł i ten sam start = duplikat."""
        if self.errors:
            return
        start, _ = self.termin()
        edytowane = self.cleaned_data.get("edytowane_id")
        # TODO(backend): kalendarz.mock.find_duplicates(tytul, start)
        dup = [e for e in mock.find_duplicates(self.cleaned_data.get("tytul", ""), start) if e.id != edytowane]
        if dup:
            raise forms.ValidationError(
                f"Duplikat: „{dup[0].tytul}” o {timezone.localtime(dup[0].start):%d.%m.%Y %H:%M} już istnieje."
            )


class KilkugodzinneForm(WspolnyFormularz):
    rodzaj = "kilkugodzinne"
    tytul = forms.CharField(label="Tytuł", max_length=200)
    data = forms.DateField(label="Data", widget=DateInput())
    godz_od = forms.TimeField(label="Start", widget=TimeInput())
    godz_do = forms.TimeField(label="Koniec", widget=TimeInput())
    strefa = forms.ChoiceField(label="Strefa czasowa", choices=STREFY, initial="Europe/Warsaw")
    miejsce = forms.CharField(label="Miejsce", max_length=300, required=False,
                              help_text="Domyślnie lokalizacja bazowa z HomeBase.")

    fieldsets = [
        ("Wydarzenie", ["tytul", "data", "godz_od", "godz_do", "strefa", "miejsce"]),
        ("Wspólne", WspolnyFormularz.wspolne_pola),
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # TODO(backend): domyślne miejsce z HomeBase — kalendarz.mock.get_home_location()
        self.fields["miejsce"].initial = mock.get_home_location()

    def clean_strefa(self):
        _strefa(self.cleaned_data["strefa"])
        return self.cleaned_data["strefa"]

    def clean(self):
        dane = super().clean()
        od, do = dane.get("godz_od"), dane.get("godz_do")
        if od and do and do <= od:
            self.add_error("godz_do", "Koniec musi być po starcie.")
        if not self.errors:
            self._sprawdz_duplikaty()
        return dane

    def termin(self):
        d, s = self.cleaned_data["data"], self.cleaned_data["strefa"]
        return (_aware(datetime.combine(d, self.cleaned_data["godz_od"]), s),
                _aware(datetime.combine(d, self.cleaned_data["godz_do"]), s))

    @classmethod
    def dane_z_terminem(cls, dane, start, koniec):
        dane = dane.copy()
        start, koniec = timezone.localtime(start), timezone.localtime(koniec)
        dane["data"] = start.strftime("%Y-%m-%d")
        dane["godz_od"] = start.strftime("%H:%M")
        dane["godz_do"] = koniec.strftime("%H:%M")
        dane["strefa"] = "Europe/Warsaw"  # godziny powyżej są już lokalne
        return dane


class OkresoweForm(KilkugodzinneForm):
    """Jednodniowe okresowe: jak kilkugodzinne + reguła powtarzania."""

    rodzaj = "okresowe"
    czestotliwosc = forms.ChoiceField(label="Powtarzaj", choices=CZESTOTLIWOSCI, initial="co_tydzien")
    interwal = forms.IntegerField(label="Co ile", min_value=1, max_value=99, initial=1,
                                  help_text="1 = za każdym razem, 2 = co drugi raz (np. co drugi miesiąc).")
    dni_tygodnia = forms.TypedMultipleChoiceField(label="Dni tygodnia", choices=DNI, coerce=int, required=False,
                                                  widget=forms.CheckboxSelectMultiple,
                                                  help_text="Wymagane przy powtarzaniu co tydzień i co 2 tygodnie.")
    koniec_typ = forms.ChoiceField(label="Koniec powtarzania", choices=KONIEC_TYP, initial="nigdy",
                                   widget=forms.RadioSelect)
    koniec_data = forms.DateField(label="Data końca", required=False, widget=DateInput())
    liczba_wystapien = forms.IntegerField(label="Liczba powtórzeń", required=False, min_value=1, max_value=999)

    fieldsets = [
        ("Wydarzenie", ["tytul", "data", "godz_od", "godz_do", "strefa", "miejsce"]),
        ("Reguła powtarzania", ["czestotliwosc", "interwal", "dni_tygodnia", "koniec_typ", "koniec_data", "liczba_wystapien"]),
        ("Wspólne", WspolnyFormularz.wspolne_pola),
    ]

    def clean(self):
        dane = super().clean()
        if dane.get("czestotliwosc") in ("co_tydzien", "co_2_tygodnie") and not dane.get("dni_tygodnia"):
            self.add_error("dni_tygodnia", "Wybierz co najmniej jeden dzień tygodnia.")
        typ = dane.get("koniec_typ")
        if typ == "data":
            kd = dane.get("koniec_data")
            if not kd:
                self.add_error("koniec_data", "Podaj datę końca powtarzania.")
            elif dane.get("data") and kd <= dane["data"]:
                self.add_error("koniec_data", "Data końca musi być po pierwszym wystąpieniu.")
        if typ == "liczba" and not dane.get("liczba_wystapien"):
            self.add_error("liczba_wystapien", "Podaj liczbę powtórzeń.")
        return dane

    def regula(self) -> mock.RegulaPowtarzania:
        return regula_z_danych(self.cleaned_data)

    @classmethod
    def dane_z_propozycja(cls, dane, propozycja: mock.WolnyTermin):
        """Jak dane_z_terminem, ale przy zmianie dnia przenosi też dni tygodnia serii."""
        dane = cls.dane_z_terminem(dane, propozycja.start, propozycja.koniec)
        r = propozycja.regula
        if r and r.dni_tygodnia and r.dni_tygodnia != [0, 1, 2, 3, 4]:
            if dane.get("czestotliwosc") == "dni_robocze":
                dane["czestotliwosc"] = "co_tydzien"
            dane.setlist("dni_tygodnia", [str(d) for d in r.dni_tygodnia])
        return dane


class KilkudnioweForm(WspolnyFormularz):
    rodzaj = "kilkudniowe"
    tytul = forms.CharField(label="Tytuł", max_length=200)
    start = forms.DateTimeField(label="Start (data i godzina)", widget=DateTimeInput())
    koniec = forms.DateTimeField(label="Koniec (data i godzina)", widget=DateTimeInput())
    strefa = forms.ChoiceField(label="Strefa czasowa", choices=STREFY, initial="Europe/Warsaw")
    miejsce = forms.CharField(label="Miejsce pobytu", max_length=300, required=False)

    fieldsets = [
        ("Wydarzenie", ["tytul", "start", "koniec", "strefa", "miejsce"]),
        ("Wspólne", WspolnyFormularz.wspolne_pola),
    ]

    def clean(self):
        dane = super().clean()
        s, k = dane.get("start"), dane.get("koniec")
        if s and k:
            s, k = s.replace(tzinfo=None), k.replace(tzinfo=None)
            if k <= s:
                self.add_error("koniec", "Koniec musi być po starcie.")
            elif k.date() == s.date():
                self.add_error("koniec", "Wydarzenie mieści się w jednym dniu: wybierz rodzaj „kilkugodzinne”.")
        if not self.errors:
            self._sprawdz_duplikaty()
        return dane

    def termin(self):
        s = self.cleaned_data["strefa"]
        return _aware(self.cleaned_data["start"], s), _aware(self.cleaned_data["koniec"], s)

    @classmethod
    def dane_z_terminem(cls, dane, start, koniec):
        dane = dane.copy()
        dane["start"] = timezone.localtime(start).strftime("%Y-%m-%dT%H:%M")
        dane["koniec"] = timezone.localtime(koniec).strftime("%Y-%m-%dT%H:%M")
        dane["strefa"] = "Europe/Warsaw"
        return dane


class CalodnioweForm(WspolnyFormularz):
    rodzaj = "calodniowe"
    tytul = forms.CharField(label="Tytuł", max_length=200)
    data_od = forms.DateField(label="Od dnia", widget=DateInput())
    data_do = forms.DateField(label="Do dnia (włącznie)", widget=DateInput())
    miejsce = forms.CharField(label="Miejsce pobytu", max_length=300, required=False)

    fieldsets = [
        ("Wydarzenie", ["tytul", "data_od", "data_do", "miejsce"]),
        ("Wspólne", WspolnyFormularz.wspolne_pola),
    ]

    def clean(self):
        dane = super().clean()
        od, do = dane.get("data_od"), dane.get("data_do")
        if od and do and do < od:
            self.add_error("data_do", "Data końca nie może być przed datą początku.")
        if not self.errors:
            self._sprawdz_duplikaty()
        return dane

    def termin(self):
        od, do = self.cleaned_data["data_od"], self.cleaned_data["data_do"]
        return (timezone.make_aware(datetime.combine(od, time(0))),
                timezone.make_aware(datetime.combine(do + timedelta(days=1), time(0))))

    @classmethod
    def dane_z_terminem(cls, dane, start, koniec):
        dane = dane.copy()
        dane["data_od"] = timezone.localtime(start).strftime("%Y-%m-%d")
        dane["data_do"] = (timezone.localtime(koniec) - timedelta(seconds=1)).strftime("%Y-%m-%d")
        return dane


FORMULARZE = {
    "kilkugodzinne": KilkugodzinneForm,
    "okresowe": OkresoweForm,
    "kilkudniowe": KilkudnioweForm,
    "calodniowe": CalodnioweForm,
}


def initial_z_wydarzenia(e: mock.Wydarzenie) -> dict:
    """Wartości początkowe formularza edycji z istniejącego wydarzenia."""
    s, k = timezone.localtime(e.start), timezone.localtime(e.koniec)
    init = {
        "tytul": e.tytul, "miejsce": e.miejsce, "kategoria": e.kategoria_id, "kalendarz": e.kalendarz_id,
        "przypomnienia": [str(m) for m in e.przypomnienia_min], "opis": e.opis, "status": e.status,
        "edytowane_id": e.id, "strefa": "Europe/Warsaw",
    }
    if e.rodzaj in ("kilkugodzinne", "okresowe"):
        init.update(data=s.date(), godz_od=s.time(), godz_do=k.time())
    if e.rodzaj == "okresowe" and e.regula:
        r = e.regula
        init.update(czestotliwosc=r.czestotliwosc, interwal=r.interwal, dni_tygodnia=[str(d) for d in r.dni_tygodnia],
                    koniec_typ=r.koniec_typ, koniec_data=r.koniec_data, liczba_wystapien=r.liczba_wystapien)
    if e.rodzaj == "kilkudniowe":
        init.update(start=s.replace(tzinfo=None), koniec=k.replace(tzinfo=None))
    if e.rodzaj == "calodniowe":
        init.update(data_od=s.date(), data_do=(k - timedelta(seconds=1)).date())
    return init


BEZ_ZMIAN = ""


class EdycjaWieluForm(NFForm):
    """Edycja kilku wydarzeń naraz: tylko wspólne pola. Puste = bez zmian."""

    kategoria = forms.TypedChoiceField(label="Kategoria", coerce=int, required=False, empty_value=None)
    kalendarz = forms.TypedChoiceField(label="Kalendarz", coerce=int, required=False, empty_value=None)
    miejsce = forms.CharField(label="Miejsce", required=False, max_length=300, help_text="Puste = bez zmian.")
    status = forms.ChoiceField(label="Status", required=False, choices=[(BEZ_ZMIAN, "— bez zmian —"), *STATUSY])
    przypomnienia = forms.MultipleChoiceField(label="Przypomnienia (zastąp)", choices=PRZYPOMNIENIA, required=False,
                                              widget=forms.CheckboxSelectMultiple)
    zastap_przypomnienia = forms.BooleanField(label="Zastąp przypomnienia powyższymi", required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["kategoria"].choices = [(BEZ_ZMIAN, "— bez zmian —")] + [(k.id, k.nazwa) for k in mock.get_categories()]
        self.fields["kalendarz"].choices = [(BEZ_ZMIAN, "— bez zmian —")] + [(k.id, k.nazwa) for k in mock.get_calendars()]

    def clean(self):
        dane = super().clean()
        zmiany = [dane.get("kategoria"), dane.get("kalendarz"), dane.get("miejsce"), dane.get("status"),
                  dane.get("zastap_przypomnienia")]
        if not any(zmiany):
            raise forms.ValidationError("Nie wybrano żadnej zmiany.")
        return dane


class ZakresForm(NFForm):
    zakres = forms.ChoiceField(
        label="Zakres zmiany",
        choices=[("to", "tylko to wystąpienie"), ("nastepne", "to i następne"), ("wszystkie", "wszystkie w serii")],
        widget=forms.RadioSelect, initial="to",
    )


class PrzesunForm(NFForm):
    tryb = forms.ChoiceField(label="Jak przesunąć", widget=forms.RadioSelect, initial="plus",
                             choices=[("plus", "o X godzin"), ("data", "na nowy termin")])
    przesuniecie_h = forms.IntegerField(label="Przesunięcie (godziny, ujemne = wcześniej)", required=False,
                                        min_value=-168, max_value=168, initial=1)
    nowy_start = forms.DateTimeField(label="Nowy start", required=False, widget=DateTimeInput(),
                                     help_text="Dla jednego wydarzenia. Czas trwania zostaje.")

    def clean(self):
        dane = super().clean()
        if dane.get("tryb") == "plus":
            if not dane.get("przesuniecie_h"):
                self.add_error("przesuniecie_h", "Podaj przesunięcie różne od zera.")
        elif dane.get("tryb") == "data" and not dane.get("nowy_start"):
            self.add_error("nowy_start", "Podaj nowy termin.")
        return dane

    def nowy_termin(self, e: mock.Wydarzenie) -> tuple[datetime, datetime]:
        if self.cleaned_data["tryb"] == "plus":
            o = timedelta(hours=self.cleaned_data["przesuniecie_h"])
            return e.start + o, e.koniec + o
        start = timezone.make_aware(self.cleaned_data["nowy_start"].replace(tzinfo=None))
        return start, start + (e.koniec - e.start)


class UsunForm(NFForm):
    potwierdzenie = forms.BooleanField(label="Tak, usuń wybrane wydarzenia", required=True,
                                       error_messages={"required": "Zaznacz potwierdzenie usunięcia."})


class SzybkieForm(NFForm):
    tekst = forms.CharField(label="Opisz wydarzenie", required=False, max_length=300,
                            help_text="Np. „Kino z Anną jutro 19:30 w Cinema City” albo „Dentysta 20.01.2027 10:00-11:00”.")
    szablon = forms.TypedChoiceField(label="lub wybierz szablon", required=False, coerce=int, empty_value=None)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # TODO(backend): szablony — kalendarz.mock.get_templates()
        self.fields["szablon"].choices = [("", "— bez szablonu —")] + [(s.id, s.nazwa) for s in mock.get_templates()]

    def clean(self):
        dane = super().clean()
        if not dane.get("tekst") and not dane.get("szablon"):
            raise forms.ValidationError("Wpisz tekst albo wybierz szablon.")
        return dane


class SzukajForm(NFForm):
    tekst = forms.CharField(label="Tekst", required=False, max_length=200)
    od = forms.DateField(label="Od", required=False, widget=DateInput())
    do = forms.DateField(label="Do", required=False, widget=DateInput())
    kategoria = forms.TypedChoiceField(label="Kategoria", required=False, coerce=int, empty_value=None)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["kategoria"].choices = [("", "wszystkie")] + [(k.id, k.nazwa) for k in mock.get_categories()]

    def clean(self):
        dane = super().clean()
        if dane.get("od") and dane.get("do") and dane["do"] < dane["od"]:
            self.add_error("do", "Koniec zakresu przed początkiem.")
        return dane


# ---- prosta ścieżka krok po kroku: najpierw „jednodniowe” albo „dłuższe”, potem tylko potrzebne pytania

TYPY = {"jednodniowe": "Jednodniowe", "dluzsze": "Dłuższe"}
CZASY = [(30, "30 minut"), (60, "1 godzinę"), (90, "1,5 godziny"), (120, "2 godziny"), (180, "3 godziny"),
         (240, "4 godziny"), (360, "6 godzin"), (480, "8 godzin")]
POWTARZAJ = [("", "nie, tylko raz"), *CZESTOTLIWOSCI]
MAKS_DNI = 60


def _blad_dnia(d: date) -> str:
    """Komunikat dla dnia, którego nie da się wybrać ("" = w porządku)."""
    if d < timezone.localdate():
        return "Ten dzień już minął. Wybierz dzisiejszy albo późniejszy."
    if d.year > timezone.localdate().year + 10:
        return "Sprawdź rok. Najpóźniej za 10 lat."
    return ""


def _regula_prosta(powtarzaj: str) -> mock.RegulaPowtarzania | None:
    """Dzień tygodnia nie jest potrzebny: wynika z dnia, od którego zaczyna się seria."""
    return regula_z_danych({"czestotliwosc": powtarzaj}) if powtarzaj else None


class JednodnioweKrokForm(NFForm):
    tytul = forms.CharField(label="Co planujesz?", max_length=200, widget=forms.TextInput(attrs={"placeholder": "np. Dentysta"}))
    data = forms.DateField(label="Którego dnia?", widget=DateInput())
    godzina = forms.TimeField(label="O której?", widget=TimeInput())
    czas_trwania = forms.TypedChoiceField(label="Ile potrwa?", coerce=int, choices=CZASY, initial=60)
    powtarzaj = forms.ChoiceField(label="Czy się powtarza?", required=False, choices=POWTARZAJ)

    def clean(self):
        d = super().clean()
        if d.get("data") and _blad_dnia(d["data"]):
            self.add_error("data", _blad_dnia(d["data"]))
        elif d.get("data") and d.get("godzina"):
            start = timezone.make_aware(datetime.combine(d["data"], d["godzina"]))
            if start < timezone.now():
                self.add_error("godzina", "Ta godzina już minęła. Wybierz późniejszą.")
            elif d.get("czas_trwania") and (start + timedelta(minutes=d["czas_trwania"])).date() != d["data"]:
                self.add_error("godzina", "Wydarzenie nie zmieści się tego dnia. Wybierz wcześniejszą godzinę albo krótszy czas.")
        return d

    def termin(self) -> tuple[datetime, datetime]:
        d = self.cleaned_data
        start = timezone.make_aware(datetime.combine(d["data"], d["godzina"]))
        return start, start + timedelta(minutes=d["czas_trwania"])

    def regula(self) -> mock.RegulaPowtarzania | None:
        return _regula_prosta(self.cleaned_data["powtarzaj"])


class DluzszeKrokForm(NFForm):
    tytul = forms.CharField(label="Co planujesz?", max_length=200, widget=forms.TextInput(attrs={"placeholder": "np. Wyjazd w góry"}))
    data_od = forms.DateField(label="Pierwszy dzień", widget=DateInput())
    data_do = forms.DateField(label="Ostatni dzień", widget=DateInput())

    def clean(self):
        d = super().clean()
        od, do = d.get("data_od"), d.get("data_do")
        if od and _blad_dnia(od):
            self.add_error("data_od", _blad_dnia(od))
        if od and do:
            if do < od:
                self.add_error("data_do", "Ostatni dzień nie może być przed pierwszym.")
            elif do == od:
                self.add_error("data_do", "To jeden dzień. Wybierz późniejszy ostatni dzień albo wróć i wybierz „Jednodniowe”.")
            elif (do - od).days >= MAKS_DNI:
                self.add_error("data_do", f"Najwyżej {MAKS_DNI} dni.")
        return d

    def termin(self) -> tuple[datetime, datetime]:
        d = self.cleaned_data
        return (timezone.make_aware(datetime.combine(d["data_od"], time(0))),
                timezone.make_aware(datetime.combine(d["data_do"] + timedelta(days=1), time(0))))


KROKI = {"jednodniowe": JednodnioweKrokForm, "dluzsze": DluzszeKrokForm}


def dane_do_zapisu(tytul: str, termin: mock.WolnyTermin, powtarzaj: str | None = None) -> tuple[str, list[tuple[str, str]]]:
    """(rodzaj, pola POST) pełnego formularza z odpowiedzi z prostej ścieżki; reszta pól ma wartości domyślne.
    powtarzaj: None = wydarzenie dłuższe (całodniowe), "" = jeden raz, inaczej klucz z CZESTOTLIWOSCI."""
    rodzaj = "calodniowe" if powtarzaj is None else "okresowe" if powtarzaj else "kilkugodzinne"
    form_cls = FORMULARZE[rodzaj]
    pusty = form_cls()
    dane = form_cls.dane_z_terminem({}, termin.start, termin.koniec)
    dane.update(tytul=tytul, status="potwierdzone", kategoria=str(pusty.fields["kategoria"].choices[0][0]),
                kalendarz=str(pusty.fields["kalendarz"].initial))
    if powtarzaj is not None:
        dane["miejsce"] = mock.get_home_location()
    if powtarzaj:
        dane.update(czestotliwosc=powtarzaj, interwal="1", koniec_typ="nigdy",
                    dni_tygodnia=str(timezone.localtime(termin.start).weekday()))
    return rodzaj, list(dane.items())


class WolneForm(NFForm):
    """Wolne terminy dla wydarzenia jednodniowego."""

    od = forms.DateField(label="Od którego dnia szukać?", widget=DateInput())
    czas_trwania = forms.TypedChoiceField(label="Ile potrwa?", coerce=int, initial=60, choices=CZASY)
    powtarzaj = forms.ChoiceField(label="Czy się powtarza?", required=False, choices=POWTARZAJ)
    godzina = forms.TimeField(label="O której najchętniej? (można pominąć)", required=False, widget=TimeInput())
    do = forms.DateField(label="Szukaj do dnia", required=False, widget=DateInput(), help_text="Puste = tydzień.")
    godz_od = forms.TimeField(label="Nie wcześniej niż", required=False, initial=time(8), widget=TimeInput())
    godz_do = forms.TimeField(label="Nie później niż", required=False, initial=time(22), widget=TimeInput())

    dodatkowe = ("do", "godz_od", "godz_do")  # schowane pod „Więcej opcji”

    def glowne_pola(self):
        return [self[n] for n in self.fields if n not in self.dodatkowe]

    def dodatkowe_pola(self):
        return [self[n] for n in self.dodatkowe]

    def dodatkowe_z_bledem(self) -> bool:
        return any(n in self.errors for n in self.dodatkowe)

    def clean(self):
        dane = super().clean()
        dane["godz_od"] = dane.get("godz_od") or time(8)
        dane["godz_do"] = dane.get("godz_do") or time(22)
        od = dane.get("od")
        if od:
            if _blad_dnia(od):
                self.add_error("od", _blad_dnia(od))
            elif "do" not in self.errors:
                dane["do"] = dane.get("do") or od + timedelta(days=6)
                if dane["do"] < od:
                    self.add_error("do", "Ten dzień jest przed początkiem szukania.")
                elif (dane["do"] - od).days > 31:
                    self.add_error("do", "Najwyżej 31 dni od początku szukania.")
        if dane["godz_do"] <= dane["godz_od"]:
            self.add_error("godz_do", "Ta godzina musi być późniejsza niż „Nie wcześniej niż”.")
        elif dane.get("godzina") and dane.get("czas_trwania"):
            start = datetime.combine(date.min, dane["godzina"])
            koniec = start + timedelta(minutes=dane["czas_trwania"])
            if dane["godzina"] < dane["godz_od"] or koniec > datetime.combine(date.min, dane["godz_do"]):
                self.add_error("godzina", f"Szukamy między {dane['godz_od']:%H:%M} a {dane['godz_do']:%H:%M}. "
                                          "Wybierz inną godzinę albo zmień to w „Więcej opcji”.")
        return dane

    def regula(self) -> mock.RegulaPowtarzania | None:
        return _regula_prosta(self.cleaned_data["powtarzaj"])


class WolneDluzszeForm(NFForm):
    """Wolne terminy dla wydarzenia dłuższego (kilka pełnych dni)."""

    od = forms.DateField(label="Od którego dnia szukać?", widget=DateInput())
    ile_dni = forms.IntegerField(label="Ile dni potrwa?", min_value=2, max_value=MAKS_DNI, initial=3)

    def glowne_pola(self):
        return list(self)

    def clean_od(self):
        if _blad_dnia(self.cleaned_data["od"]):
            raise forms.ValidationError(_blad_dnia(self.cleaned_data["od"]))
        return self.cleaned_data["od"]


class ZaproszenieForm(NFForm):
    """Zaproszenie na wydarzenie od osoby z zewnątrz (także niezalogowanej).
    TODO(backend): zapis jako propozycja do akceptacji + powiadomienie właściciela; limit zgłoszeń (antyspam)."""

    kto = forms.CharField(label="Twoje imię", max_length=80)
    kontakt = forms.CharField(label="Kontakt zwrotny", max_length=120,
                              help_text="E-mail albo telefon — żebym mógł odpowiedzieć.")
    tytul = forms.CharField(label="Na co zapraszasz?", max_length=200)
    data = forms.DateField(label="Data", widget=DateInput())
    godz_od = forms.TimeField(label="Od", widget=TimeInput())
    godz_do = forms.TimeField(label="Do", widget=TimeInput())
    miejsce = forms.CharField(label="Miejsce", max_length=300, required=False)
    wiadomosc = forms.CharField(label="Wiadomość", required=False, max_length=1000,
                                widget=forms.Textarea(attrs={"rows": 3}))

    fieldsets = [
        ("Kto zaprasza", ["kto", "kontakt"]),
        ("Wydarzenie", ["tytul", "data", "godz_od", "godz_do", "miejsce", "wiadomosc"]),
    ]

    def clean(self):
        d = super().clean()
        if d.get("data") and d["data"] < timezone.localdate():
            self.add_error("data", "Ta data już minęła.")
        if d.get("godz_od") and d.get("godz_do") and d["godz_do"] <= d["godz_od"]:
            self.add_error("godz_do", "Koniec musi być po początku.")
        return d

    def termin(self) -> tuple[datetime, datetime]:
        d = self.cleaned_data
        strefa = timezone.get_current_timezone()
        return (datetime.combine(d["data"], d["godz_od"], tzinfo=strefa),
                datetime.combine(d["data"], d["godz_do"], tzinfo=strefa))
