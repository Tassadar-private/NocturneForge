from django.urls import path

from . import views

app_name = "finanse"

urlpatterns = [
    path("", views.index, name="index"),  # ?m=RRRR-MM
    path("przychody/", views.przychody, name="przychody"),
    path("budzet/", views.budzet, name="budzet"),
    path("stale/", views.stale, name="stale"),
    path("stale/subskrypcje/", views.subskrypcje, name="subskrypcje"),
    path("stale/vps/", views.vps, name="vps"),
    path("zmienne/", views.zmienne, name="zmienne"),  # ?kategoria=
    path("oszczednosci/", views.oszczednosci, name="oszczednosci"),
    path("miesiac/", views.miesiac, name="miesiac"),
    path("rok/", views.rok, name="rok"),  # ?r=RRRR
    path("transakcje/", views.transakcje, name="transakcje"),  # ?typ=&zrodlo=
    path("transakcje/dodaj/", views.transakcja_dodaj, name="transakcja_dodaj"),
    path("formularz/<slug:klucz>/", views.formularz, name="formularz"),
]
