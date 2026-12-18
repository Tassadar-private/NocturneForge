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
    path("pokoje/", views.pokoje, name="pokoje"),
    path("pokoje/dodaj/", views.pokoje_dodaj, name="pokoje_dodaj"),
]
