from django.urls import path

from . import views

app_name = "planowanie"

urlpatterns = [
    path("", views.index, name="index"),
    path("cele/", views.cele, name="cele"),
    path("tydzien/", views.tydzien, name="tydzien"),  # ?od=RRRR-MM-DD
    path("dzis/", views.dzis, name="dzis"),
    path("zadania/", views.zadania, name="zadania"),  # ?priorytet=
    path("zadania/<int:id>/zrobione/", views.zadanie_zrobione, name="zadanie_zrobione"),
    path("inbox/", views.inbox, name="inbox"),
    path("inbox/<int:id>/priorytet/", views.inbox_priorytet, name="inbox_priorytet"),
    path("kiedys/", views.kiedys, name="kiedys"),
    path("przeglad/", views.przeglad, name="przeglad"),
    path("kariera/", views.kariera, name="kariera"),
    path("kariera/cel/", views.cel_zawodowy, name="cel_zawodowy"),
    path("kariera/dokumenty/", views.dokumenty, name="dokumenty"),
    path("kariera/oferty/", views.oferty, name="oferty"),  # ?zrodlo=
    path("kariera/oferty/<int:id>/", views.oferta, name="oferta"),
    path("kariera/oferty/<int:id>/aplikuj/", views.aplikuj, name="aplikuj"),
    path("kariera/rekrutacje/", views.rekrutacje, name="rekrutacje"),
    path("kariera/rekrutacje/<int:id>/", views.rekrutacja, name="rekrutacja"),
    path("formularz/<slug:klucz>/", views.formularz, name="formularz"),
]
