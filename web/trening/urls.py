from django.urls import path

from . import views

app_name = "trening"

urlpatterns = [
    path("", views.index, name="index"),
    path("cel/", views.cel, name="cel"),
    path("regeneracja/", views.regeneracja, name="regeneracja"),
    path("plan/", views.plan, name="plan"),  # ?typ=sila|cardio|mobilnosc
    path("plan/zmien/", views.zmien_plan, name="zmien_plan"),
    path("log/", views.log, name="log"),  # ?typ=
    path("log/dodaj/", views.log_dodaj, name="log_dodaj"),
    path("log/<int:id>/", views.log_wpis, name="log_wpis"),
    path("pomiary/", views.pomiary, name="pomiary"),
    path("postep/", views.postep, name="postep"),
]
