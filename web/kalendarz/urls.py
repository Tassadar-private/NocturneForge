from django.urls import path

from . import views

app_name = "kalendarz"

urlpatterns = [
    path("", views.index, name="index"),  # widok tygodnia (?od=RRRR-MM-DD)
    path("miesiac/", views.miesiac, name="miesiac"),  # ?m=RRRR-MM
    path("dodaj/", views.dodaj, name="dodaj"),
    path("dodaj/krok/<slug:typ>/", views.krok, name="krok"),  # typ: jednodniowe|dluzsze; ?sprawdz=1 = wynik
    path("dodaj/szybkie/", views.szybkie, name="szybkie"),
    path("dodaj/<slug:rodzaj>/", views.dodaj_rodzaj, name="dodaj_rodzaj"),
    path("regula/podglad/", views.regula_podglad, name="regula_podglad"),
    path("wydarzenie/<str:id>/", views.wydarzenie, name="wydarzenie"),
    path("wybierz/", views.wybierz, name="wybierz"),  # ?akcja=edytuj|przesun|usun
    path("akcja/<slug:akcja>/", views.akcja, name="akcja"),  # ?ids=…&zakres=…
    path("szukaj/", views.szukaj, name="szukaj"),
    path("wolne-terminy/", views.wolne, name="wolne"),  # ?typ=jednodniowe|dluzsze
    path("jak-dzialac/", views.jak_dzialac, name="jak_dzialac"),
    # Dla wszystkich (także niezalogowanych): sprawdzenie terminu i zaproszenie.
    path("sprawdz/", views.sprawdz, name="sprawdz"),  # ?od=RRRR-MM-DD
    path("zaproszenie/", views.zaproszenie, name="zaproszenie"),  # ?dzien=RRRR-MM-DD
]
