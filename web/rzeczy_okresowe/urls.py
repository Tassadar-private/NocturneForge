from django.urls import path

from . import views

app_name = "rzeczy_okresowe"

urlpatterns = [
    path("", views.index, name="index"),  # Dziś i zaległe
    path("zadanie/<int:id>/", views.zadanie, name="zadanie"),
    path("zadanie/<int:id>/akcja/", views.akcja, name="akcja"),
    path("dodaj/", views.dodaj, name="dodaj"),
    path("dodaj/<slug:kategoria>/", views.dodaj_rodzaj, name="dodaj_rodzaj"),
    path("dodaj/<slug:kategoria>/<slug:rodzaj>/", views.dodaj_form, name="dodaj_form"),
    path("leki/", views.leki, name="leki"),
    path("leki/<int:id>/", views.lek, name="lek"),
    path("leki/<int:id>/dawka/", views.dawka, name="dawka"),  # ?godz=HH:MM
    path("szablony/", views.szablony, name="szablony"),
    path("szablony/<int:id>/", views.szablon, name="szablon"),  # ?data=RRRR-MM-DD
    path("nawyki/", views.nawyki, name="nawyki"),
    path("nawyki/dodaj/", views.nawyk_dodaj, name="nawyk_dodaj"),
    path("koszty/", views.koszty, name="koszty"),  # ?rok=RRRR
]
