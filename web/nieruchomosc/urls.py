from django.urls import path

from . import views

app_name = "nieruchomosc"

urlpatterns = [
    path("", views.index, name="index"),
    # Obecne mieszkanie
    path("obecne/", views.obecne, name="obecne"),
    path("usterki/", views.usterki, name="usterki"),  # ?mieszkanie=&status=
    path("usterki/dodaj/", views.usterki_dodaj, name="usterki_dodaj"),
    path("usterki/<int:id>/", views.usterka, name="usterka"),
    # Mieszkania na wynajem
    path("wynajem/", views.wynajem, name="wynajem"),
    path("mieszkanie/<int:id>/", views.mieszkanie, name="mieszkanie"),
    path("mieszkanie/<int:id>/wplaty/", views.wplaty, name="wplaty"),  # ?status=zaplacone|zalegle
    path("mieszkanie/<int:id>/najem/", views.najem_form, name="najem"),
    path("mieszkanie/<int:id>/ogloszenie/", views.ogloszenie, name="ogloszenie"),
    path("wplaty/<int:id>/przypomnij/", views.przypomnij, name="przypomnij"),
    # Zakup kolejnych
    path("oferty/", views.oferty, name="oferty"),  # ?status=
    path("oferty/kalkulator/", views.kalkulator, name="kalkulator"),
    path("oferty/<int:id>/", views.oferta, name="oferta"),
    path("oferty/<int:id>/ogledziny/", views.ogledziny, name="ogledziny"),
    path("oferty/<int:id>/zakup/", views.zakup, name="zakup"),
    path("oferty/<int:id>/odrzuc/", views.oferta_odrzuc, name="oferta_odrzuc"),
    # Własny dom
    path("dom/", views.dom, name="dom"),
    path("dzialki/<int:id>/", views.dzialka, name="dzialka"),
    path("dzialki/<int:id>/odrzuc/", views.dzialka_odrzuc, name="dzialka_odrzuc"),
    path("dom/plan/", views.plan, name="plan"),
    path("dom/budowa/", views.budowa, name="budowa"),
    path("dom/budowa/dodaj/", views.budowa_dodaj, name="budowa_dodaj"),
    path("dom/przeprowadzka/", views.przeprowadzka, name="przeprowadzka"),
]
