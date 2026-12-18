"""Middleware dostępu: każde żądanie przechodzi przez rejestr z wspolne/dostep.py.

Polityka „domyślnie odmów”: widok bez wpisu w rejestrze jest tylko dla właściciela.
- anonim na stronie chronionej → 302 na /logowanie/?next=… (HTMX: 200 + HX-Redirect),
- gość bez dostępu → 403 z szablonem 403.html (bez szczegółów, co tam jest).
Wyjątki: pliki statyczne, /logowanie/, robots.txt, przełącznik podglądu roli
i linki gości do prezentów (/prezenty/g/<token>/…, token sprawdza widok).
"""

from __future__ import annotations

from urllib.parse import urlencode

from django.conf import settings
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse

from . import dostep


class DostepMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        static = "/" + settings.STATIC_URL.lstrip("/")
        if request.path_info.startswith(static):
            return None
        match = request.resolver_match
        nazwa = match.view_name if match else ""
        if nazwa.startswith(dostep.PREFIKS_TOKENU):
            return None
        if dostep.dozwolone(request, nazwa):
            return None
        if dostep.rola(request) == dostep.ANONIM:
            cel = reverse("wspolne:logowanie") + "?" + urlencode({"next": request.get_full_path()})
            if getattr(request, "htmx", False):
                odp = HttpResponse(status=200)
                odp["HX-Redirect"] = cel
                return odp
            return HttpResponseRedirect(cel)
        return render(request, "403.html", status=403)
