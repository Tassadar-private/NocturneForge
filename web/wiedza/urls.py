from django.urls import path

from . import views

app_name = "wiedza"

urlpatterns = [
    path("", views.index, name="index"),  # PROGRAM NAUKI IT
    path("sciezka/<slug:slug>/", views.sciezka, name="sciezka"),
    path("certyfikat/<slug:slug>/", views.certyfikat, name="certyfikat"),
    path("certyfikat/<slug:slug>/samoocena/", views.samoocena, name="samoocena"),
    path("certyfikat/<slug:slug>/sesja/", views.sesja, name="sesja"),
    path("certyfikat/<slug:slug>/egzamin-probny/", views.egzamin_probny, name="egzamin_probny"),
    path("certyfikat/<slug:slug>/rejestracja/", views.rejestracja, name="rejestracja"),
    path("certyfikat/<slug:slug>/wynik/", views.wynik, name="wynik"),
    path("umiejetnosci/", views.umiejetnosci, name="umiejetnosci"),
    path("umiejetnosci/dowod/", views.dowod, name="dowod"),
    path("platformy/", views.platformy, name="platformy"),
    path("homelab/", views.homelab, name="homelab"),
    path("runbooki/", views.runbooki, name="runbooki"),
    path("runbooki/dodaj/", views.runbook_dodaj, name="runbook_dodaj"),
    path("runbooki/<int:id>/", views.runbook, name="runbook"),
]
