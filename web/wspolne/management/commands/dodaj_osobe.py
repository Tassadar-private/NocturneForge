"""python web/manage.py dodaj_osobe IMIĘ [IMIĘ ...] --grupa rodzina|znajomi

Dodaje osoby do lokalnej bazy, bez haseł. Istniejące pomija, więc można uruchomić ponownie.
"""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from wspolne import osoby
from wspolne.mock import GRUPY_GOSCI


class Command(BaseCommand):
    help = "Dodaje osoby z dostępem (bez haseł) do grupy rodzina albo znajomi."

    def add_arguments(self, parser):
        parser.add_argument("nazwy", nargs="+")
        parser.add_argument("--grupa", choices=list(GRUPY_GOSCI), required=True)

    def handle(self, *args, nazwy, grupa, **options):
        if not settings.NF_BAZA:
            raise CommandError("Najpierw uruchom bazę: bash skrypty/baza.sh start")
        for nazwa in (n.strip() for n in nazwy):
            login = osoby.login_z_nazwy(nazwa)
            blad = osoby.blad_loginu(login)
            if blad:
                self.stdout.write(f"Pomijam: {nazwa}. {blad}")
                continue
            osoby.dodaj(nazwa, grupa, login=login)
            self.stdout.write(f"Dodano: {nazwa} (login: {login}, grupa: {GRUPY_GOSCI[grupa]})")
        self.stdout.write("Hasła ustawisz na stronie /dostepy/ przyciskiem „Ustaw hasło”.")
