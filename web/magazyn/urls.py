from django.urls import path

from . import views

app_name = "magazyn"

urlpatterns = [
    path("", views.index, name="index"),
    # Dodawanie
    path("dodaj/", views.dodaj, name="dodaj"),
    path("dodaj/szkice/<slug:zrodlo>/", views.szkice, name="szkice"),  # mail | link | paragon
    path("dodaj/reczne/", views.czy_jest, name="czy_jest"),  # ?nazwa= → Przedmiot już jest?
    path("dodaj/nowy/", views.nowy, name="nowy"),
    path("dodaj/partia/<int:id>/", views.partia, name="partia"),
    path("dodaj/lista-zakupow/", views.lista_zakupow, name="lista_zakupow"),
    path("lista-zakupow/dodaj/<int:id>/", views.dodaj_do_listy, name="dodaj_do_listy"),
    # Usuwanie
    path("usun/", views.usun_wybor, name="usun_wybor"),
    path("usun/<int:id>/", views.usun, name="usun"),
    # Wypożyczenia
    path("wypozyczenia/", views.wypozyczenia, name="wypozyczenia"),
    path("wypozyczenia/nowe/", views.wypozyczenie_nowe, name="wypozyczenie_nowe"),  # ?kierunek=
    path("wypozyczenia/zwrot/", views.zwrot_wybor, name="zwrot_wybor"),
    path("wypozyczenia/<int:id>/zwrot/", views.zwrot, name="zwrot"),
    path("wypozyczenia/<int:id>/przedluz/", views.przedluz, name="przedluz"),
    # Szukanie i karta
    path("szukaj/", views.szukaj, name="szukaj"),
    path("szukaj/podpowiedzi/", views.podpowiedzi, name="podpowiedzi"),
    path("przedmiot/<int:id>/", views.karta, name="karta"),
    path("przedmiot/<int:id>/przenies/", views.przenies, name="przenies"),  # ?tryb=popraw
    # Gwarancje
    path("gwarancje/", views.gwarancje, name="gwarancje"),
    path("gwarancje/dodaj/", views.gwarancja_dodaj, name="gwarancja_dodaj"),
    path("gwarancje/reklamacja/", views.reklamacja_nowa, name="reklamacja_nowa"),
    path("gwarancje/reklamacje/", views.reklamacje, name="reklamacje"),
    path("gwarancje/reklamacje/<int:id>/status/", views.reklamacja_status, name="reklamacja_status"),
    path("gwarancje/archiwum/", views.archiwum, name="archiwum"),
]
