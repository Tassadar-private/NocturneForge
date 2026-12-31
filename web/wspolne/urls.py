from django.urls import path

from . import views

app_name = "wspolne"

urlpatterns = [
    path("", views.start, name="index"),
    path("agenci/", views.agenci, name="agenci"),
    path("plan-budowy/", views.plan_budowy, name="plan_budowy"),
    path("plan-budowy/zapisz/", views.plan_budowy_zapisz, name="plan_budowy_zapisz"),
    path("o-projekcie/", views.o_projekcie, name="o_projekcie"),
    path("agenci/lista/", views.agenci_lista, name="agenci_lista"),
    path("agenci/<slug:slug>/", views.agent, name="agent"),
    path("lokalizacje/", views.lokalizacje, name="lokalizacje"),
    path("kategorie/", views.kategorie, name="kategorie"),
    path("kategorie/dodaj/", views.kategorie_dodaj, name="kategorie_dodaj"),
    path("kategorie/<int:id>/edytuj/", views.kategorie_edytuj, name="kategorie_edytuj"),
    path("kategorie/<int:id>/usun/", views.kategorie_usun, name="kategorie_usun"),
    path("logowanie/", views.logowanie, name="logowanie"),
    path("wylogowanie/", views.wylogowanie, name="wylogowanie"),
    path("robots.txt", views.robots, name="robots"),
    path("podglad-roli/", views.podglad_roli, name="podglad_roli"),
    path("dostepy/", views.dostepy, name="dostepy"),
    path("dostepy/dodaj/", views.dostepy_dodaj, name="dostepy_dodaj"),
    path("dostepy/<int:id>/zapisz/", views.dostepy_zapisz, name="dostepy_zapisz"),
    path("dostepy/<int:id>/haslo/", views.dostepy_haslo, name="dostepy_haslo"),
    path("dostepy/<int:id>/usun/", views.dostepy_usun, name="dostepy_usun"),
]
