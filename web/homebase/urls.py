from django.urls import path

from . import views

app_name = "homebase"

urlpatterns = [
    path("", views.index, name="index"),
    path("lokalizacja/", views.lokalizacja, name="lokalizacja"),
    path("miejsca/", views.miejsca, name="miejsca"),
    path("miejsca/dodaj/", views.miejsca_dodaj, name="miejsca_dodaj"),
    path("obowiazki/", views.obowiazki, name="obowiazki"),
    path("obowiazki/dodaj/", views.obowiazki_dodaj, name="obowiazki_dodaj"),
    path("obowiazki/<int:id>/zrobione/", views.obowiazki_wykonane, name="obowiazki_wykonane"),
    path("siec/", views.siec, name="siec"),
    path("smart/", views.smart, name="smart"),
    path("kontakty/", views.kontakty, name="kontakty"),
    path("kontakty/dodaj/", views.kontakty_dodaj, name="kontakty_dodaj"),
    path("kontakty/<int:id>/edytuj/", views.kontakty_edytuj, name="kontakty_edytuj"),
    path("kontakty/<int:id>/usun/", views.kontakty_usun, name="kontakty_usun"),
    path("pokoje/", views.pokoje, name="pokoje"),
    path("pokoje/dodaj/", views.pokoje_dodaj, name="pokoje_dodaj"),
    path("pokoje/<int:id>/edytuj/", views.pokoje_edytuj, name="pokoje_edytuj"),
    path("pokoje/<int:id>/usun/", views.pokoje_usun, name="pokoje_usun"),
]
