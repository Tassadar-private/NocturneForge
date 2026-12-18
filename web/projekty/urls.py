from django.urls import path

from . import views

app_name = "projekty"

urlpatterns = [
    path("", views.index, name="index"),
    path("kombucza/", views.kombucza, name="kombucza"),
    path("kombucza/krok/<slug:slug>/", views.krok, name="krok"),
    path("kombucza/podpowiedz/", views.podpowiedz, name="podpowiedz"),
    path("kombucza/dziennik/", views.dziennik, name="dziennik"),
    path("kombucza/dziennik/<int:id>/", views.partia, name="partia"),
]
