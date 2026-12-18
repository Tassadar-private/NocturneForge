"""Lista modułów w nawigacji (kolejność jak w menu)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Modul:
    app: str  # app_name w urls.py
    nazwa: str
    opis: str


MODULY: list[Modul] = [
    Modul("kalendarz", "Kalendarz", "Wydarzenia, wolne terminy, konflikty"),
    Modul("planowanie", "Planowanie", "Cele, plan tygodnia, inbox, kariera"),
    Modul("rzeczy_okresowe", "Rzeczy okresowe", "Dziś i zaległe, leki, nawyki"),
    Modul("magazyn", "Magazyn", "Przedmioty, wypożyczenia, gwarancje"),
    Modul("jedzenie", "Jedzenie", "Przepisy, makro, plan posiłków"),
    Modul("trening", "Trening", "Plan, log, pomiary"),
    Modul("finanse", "Finanse", "Budżet, przychody, wydatki"),
    Modul("praca", "Praca", "R2M, rozwój, szukanie pracy"),
    Modul("wiedza", "Wiedza", "Ścieżki IT, certyfikaty, umiejętności"),
    Modul("biblioteka", "Biblioteka", "Książki, filmy, seriale, gry"),
    Modul("projekty", "Projekty", "Kombucza i inne projekty"),
    Modul("wycieczki", "Wycieczki", "Plany wyjazdów, oceny miejsc"),
    Modul("nieruchomosc", "Nieruchomość", "Mieszkanie, najem, własny dom"),
    Modul("homebase", "HomeBase", "Dom, sieć, obowiązki, kontakty"),
    Modul("elektronika", "Elektronika", "Sprzęt, serwis, DIY, wishlist"),
    Modul("prezenty", "Prezenty", "Lista życzeń, rezerwacje, pomysły"),
]

MODULY_PO_APP = {m.app: m for m in MODULY}
