from django.urls import path

from . import views

app_name = "biblioteka"

urlpatterns = [
    path("", views.index, name="index"),
    path("ksiazki/dodaj/", views.dodaj_ksiazke, name="dodaj_ksiazke"),
    path("ksiazki/szukaj/", views.szukaj_ksiazek, name="szukaj_ksiazek"),
    path("filmy/dodaj/", views.dodaj_ekran, name="dodaj_ekran"),  # film czy serial?
    path("filmy/dodaj/film/", views.dodaj_film, name="dodaj_film"),
    path("filmy/dodaj/serial/", views.dodaj_serial, name="dodaj_serial"),
    path("filmy/szukaj/", views.szukaj_ekran, name="szukaj_ekran"),  # ?rodzaj=film|serial|oba
    path("gry/dodaj/", views.dodaj_gre, name="dodaj_gre"),
    path("gry/szukaj/", views.szukaj_gier, name="szukaj_gier"),
    path("pozycja/<int:id>/", views.pozycja, name="pozycja"),
    path("pozycja/<int:id>/postep/", views.postep, name="postep"),
    path("polecanie/", views.polecanie, name="polecanie"),
    path("statystyki/", views.statystyki, name="statystyki"),
    path("<slug:kategoria>/", views.lista, name="lista"),  # ksiazki | filmy | gry, ?status=
]
