from django.urls import path

from . import views

app_name = "elektronika"

urlpatterns = [
    path("", views.index, name="index"),
    path("sprzet/", views.sprzet, name="sprzet"),  # ?typ=
    path("sprzet/dodaj/", views.urzadzenie_dodaj, name="urzadzenie_dodaj"),
    path("sprzet/<int:id>/", views.karta, name="karta"),
    path("sprzet/<int:id>/edytuj/", views.urzadzenie_edytuj, name="urzadzenie_edytuj"),
    path("sprzet/<int:id>/serwis/", views.serwis_dodaj, name="serwis_dodaj"),
    path("serwis/", views.serwis, name="serwis"),
    path("serwis/<int:id>/wykonano/", views.serwis_wykonano, name="serwis_wykonano"),
    path("diy/", views.diy, name="diy"),  # ?status=
    path("diy/dodaj/", views.diy_dodaj, name="diy_dodaj"),
    path("do-kupienia/", views.do_kupienia, name="do_kupienia"),
    path("do-kupienia/dodaj/", views.wishlist_dodaj, name="wishlist_dodaj"),
]
