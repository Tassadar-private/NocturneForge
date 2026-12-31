from django.contrib import admin

from .models import Kategoria, Kontakt, Lokalizacja, Osoba, Przydzial


class PrzydzialInline(admin.TabularInline):
    model = Przydzial
    extra = 0


@admin.register(Osoba)
class OsobaAdmin(admin.ModelAdmin):
    list_display = ["user", "wazne_do"]
    list_select_related = ["user"]
    inlines = [PrzydzialInline]


@admin.register(Kategoria)
class KategoriaAdmin(admin.ModelAdmin):
    list_display = ["nazwa", "modul", "kolor"]
    list_filter = ["modul"]


@admin.register(Kontakt)
class KontaktAdmin(admin.ModelAdmin):
    list_display = ["__str__", "rola"]
    list_filter = ["rola"]
    search_fields = ["imie", "nazwisko"]


@admin.register(Lokalizacja)
class LokalizacjaAdmin(admin.ModelAdmin):
    list_display = ["nazwa", "poziom", "rodzic", "kod_qr"]
    list_filter = ["poziom"]
    list_select_related = ["rodzic"]
