from django.db import migrations

KATEGORIE = {
    "kalendarz": ["Praca", "Dom", "Zdrowie", "Nauka", "Znajomi", "Wyjazdy"],
    "magazyn": ["Spożywcze", "Chemia", "Elektronika", "Narzędzia", "Ubrania"],
    "rzeczy_okresowe": ["zdrowie", "dom", "auto", "dokumenty", "finanse", "IT", "ludzie", "zwierzęta"],
    "finanse": ["Jedzenie", "Mieszkanie", "Transport", "Rozrywka", "Elektronika", "Wyjazdy", "Subskrypcje"],
}
KOLORY = ["niebieski", "zielony", "zolty", "czerwony", "fioletowy", "szary", "pomaranczowy", "turkusowy"]


def utworz(apps, schema_editor):
    Kategoria = apps.get_model("wspolne", "Kategoria")
    for modul, nazwy in KATEGORIE.items():
        for nr, nazwa in enumerate(nazwy):
            Kategoria.objects.get_or_create(modul=modul, nazwa=nazwa, defaults={"kolor": KOLORY[nr]})


class Migration(migrations.Migration):
    dependencies = [("wspolne", "0003_kategorie_kontakty_lokalizacje")]

    # Cofnięcie nic nie usuwa: tabelę i tak kasuje cofnięcie 0003.
    operations = [migrations.RunPython(utworz, migrations.RunPython.noop)]
