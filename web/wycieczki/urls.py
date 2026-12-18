from django.urls import path

from . import views

app_name = "wycieczki"

urlpatterns = [
    path("", views.index, name="index"),
    path("pomysl/", views.pomysl, name="pomysl"),
    path("wyjazd/<int:id>/", views.wyjazd, name="wyjazd"),
    path("wyjazd/<int:id>/planowanie/", views.planowanie, name="planowanie"),
    path("wyjazd/<int:id>/plan-dnia/", views.plan_dnia, name="plan_dnia"),
    path("wyjazd/<int:id>/pakowanie/", views.pakowanie, name="pakowanie"),
    path("wyjazd/<int:id>/po-wyjezdzie/", views.po_wyjezdzie, name="po_wyjezdzie"),
    path("wyjazd/<int:id>/rozliczenie/", views.rozliczenie, name="rozliczenie"),
    path("ocena/", views.ocena_wybor, name="ocena_wybor"),
    path("ocena/skala/", views.skala, name="skala"),
    path("ocena/<slug:typ>/", views.ocena, name="ocena"),  # ?miejsce=<id>
    path("baza/", views.baza, name="baza"),  # ?miasto=&typ=&min_ocena=&wrocilbym=&ocena_od=
    path("miejsce/<int:id>/", views.miejsce, name="miejsce"),  # ?dziala=tak|nie (fragment decyzji)
    path("miejsce/<int:id>/zamknij/", views.zamknij, name="zamknij"),
    path("miejsce/<int:id>/uzyj/", views.uzyj, name="uzyj"),
    path("kalibracja/", views.kalibracja, name="kalibracja"),
]
