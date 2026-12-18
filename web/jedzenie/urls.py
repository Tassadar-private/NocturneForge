from django.urls import path

from . import views

app_name = "jedzenie"

urlpatterns = [
    path("", views.index, name="index"),
    # Moduł przepisów
    path("przepisy/", views.przepisy, name="przepisy"),  # ?q=
    path("przepisy/dodaj/", views.przepis_dodaj, name="przepis_dodaj"),  # ?wiersze=N
    path("przepisy/<int:id>/", views.przepis, name="przepis"),
    path("przepisy/<int:id>/makro/", views.makro, name="makro"),  # GET: zmiana makro, POST: zapis wersji
    path("przepisy/<int:id>/makro/podglad/", views.makro_podglad, name="makro_podglad"),
    path("produkty/", views.produkty, name="produkty"),  # ?q=
    # Plan posiłków
    path("plan/", views.plan, name="plan"),  # ?tydzien=YYYY-MM-DD
    path("plan/dodaj/", views.plan_dodaj, name="plan_dodaj"),  # ?dzien=
    # Spiżarnia i zakupy
    path("spizarnia/", views.spizarnia, name="spizarnia"),  # ?miejsce=lodówka|spiżarnia
    path("zakupy/", views.zakupy, name="zakupy"),
    path("zakupy/dodaj/", views.zakupy_dodaj, name="zakupy_dodaj"),
    path("zakupy/<int:id>/odhacz/", views.zakupy_odhacz, name="zakupy_odhacz"),
]
