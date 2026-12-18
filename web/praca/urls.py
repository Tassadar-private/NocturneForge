from django.urls import path

from . import views

app_name = "praca"

urlpatterns = [
    path("", views.index, name="index"),
    path("r2m/", views.r2m, name="r2m"),  # ?obszar=
    path("r2m/zgloszenia/<int:id>/", views.zgloszenie, name="zgloszenie"),
    path("runbooki/", views.runbooki, name="runbooki"),
    path("runbooki/<int:id>/", views.runbook, name="runbook"),
    path("rozwoj/", views.rozwoj, name="rozwoj"),
    path("szukanie/", views.szukanie, name="szukanie"),
    path("szukanie/cv/", views.cv, name="cv"),
    path("szukanie/aplikacje/", views.aplikacje, name="aplikacje"),  # ?status=
    path("szukanie/aplikacje/nowa/", views.aplikacja_nowa, name="aplikacja_nowa"),
    path("szukanie/aplikacje/<int:id>/", views.aplikacja, name="aplikacja"),
    path("szukanie/celowanie/", views.celowanie, name="celowanie"),
    path("formularz/<slug:klucz>/", views.formularz, name="formularz"),
]
