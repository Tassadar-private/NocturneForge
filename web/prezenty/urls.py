from django.urls import path

from . import views

app_name = "prezenty"

urlpatterns = [
    # Widoki gościa (wspolne/dostep.py: WIDOKI_GOSCIA["prezenty"]); właściciel też może je otworzyć.
    path("", views.index, name="index"),
    path("pozycja/<int:id>/", views.pozycja, name="pozycja"),
    path("pozycja/<int:id>/kupuje/", views.kupuje, name="kupuje"),
    path("rezerwacja/<int:id>/cofnij/", views.cofnij, name="cofnij"),
    path("nie-wiem/", views.nie_wiem, name="nie_wiem"),
    path("tego-juz-mam/", views.mam, name="mam"),
    path("pomysly/", views.pomysly, name="pomysly"),
    # Tylko właściciel (brak wpisu w rejestrze = tylko właściciel).
    path("dodaj/", views.dodaj, name="dodaj"),
    path("pozycja/<int:id>/edytuj/", views.edytuj, name="edytuj"),
    path("pozycja/<int:id>/status/", views.status, name="status"),
    path("pozycja/<int:id>/otrzymalem/", views.otrzymalem, name="otrzymalem"),
    path("zrodla/", views.zrodla, name="zrodla"),
    path("preferencje/", views.preferencje, name="preferencje"),
    path("linki/", views.linki, name="linki"),
    path("linki/dodaj/", views.link_dodaj, name="link_dodaj"),
    path("linki/<int:id>/uniewaznij/", views.link_uniewaznij, name="link_uniewaznij"),
    # Linki z tokenem (PREFIKS_TOKENU "prezenty:g_": middleware przepuszcza, token sprawdza widok).
    path("g/<str:token>/", views.g_index, name="g_index"),
    path("g/<str:token>/pozycja/<int:id>/", views.g_pozycja, name="g_pozycja"),
    path("g/<str:token>/pozycja/<int:id>/kupuje/", views.g_kupuje, name="g_kupuje"),
    path("g/<str:token>/rezerwacja/<int:id>/cofnij/", views.g_cofnij, name="g_cofnij"),
    path("g/<str:token>/nie-wiem/", views.g_nie_wiem, name="g_nie_wiem"),
    path("g/<str:token>/tego-juz-mam/", views.g_mam, name="g_mam"),
    path("g/<str:token>/pomysly/", views.g_pomysly, name="g_pomysly"),
]
