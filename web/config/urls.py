"""Główne adresy NocturneForge. Każda aplikacja ma własny urls.py z app_name."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("", include("wspolne.urls")),
    path("kalendarz/", include("kalendarz.urls")),
    path("magazyn/", include("magazyn.urls")),
    path("biblioteka/", include("biblioteka.urls")),
    path("rzeczy-okresowe/", include("rzeczy_okresowe.urls")),
    path("wiedza/", include("wiedza.urls")),
    path("jedzenie/", include("jedzenie.urls")),
    path("wycieczki/", include("wycieczki.urls")),
    path("nieruchomosc/", include("nieruchomosc.urls")),
    path("planowanie/", include("planowanie.urls")),
    path("praca/", include("praca.urls")),
    path("projekty/", include("projekty.urls")),
    path("trening/", include("trening.urls")),
    path("finanse/", include("finanse.urls")),
    path("homebase/", include("homebase.urls")),
    path("elektronika/", include("elektronika.urls")),
    path("prezenty/", include("prezenty.urls")),
    # Panel admina wymaga bazy i logowania (backend).
    path("admin/", admin.site.urls),
]
