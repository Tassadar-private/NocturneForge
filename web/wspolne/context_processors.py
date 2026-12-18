from django.conf import settings

from . import dostep, konto, mock
from .forms import LogowanieForm, PodgladRoliForm
from .nav import MODULY, MODULY_PO_APP


def nawigacja(request):
    """Moduły dostępne dla bieżącej roli, aktywny moduł, szuflady i etykieta widoczności."""
    match = getattr(request, "resolver_match", None)
    aktywny = match.app_name if match else ""
    widok = match.view_name if match else ""
    rola = dostep.rola(request)
    dostepne = dostep.moduly_dostepne(request)
    ctx = {
        "nav_moduly": [m for m in MODULY if m.app in dostepne],
        "nav_aktywny": aktywny,
        "nav_modul": MODULY_PO_APP.get(aktywny),
        "nf_rola": rola,
        "jest_wlascicielem": rola == dostep.WLASCICIEL,
        # Pusty formularz do szuflady logowania w base.html.
        "logowanie_form": LogowanieForm(initial={"next": request.get_full_path()}),
        "zalogowany_jako": konto.zalogowany(request),
        # Szuflada „Stan agentów” tylko dla właściciela.
        "pokaz_agentow": rola == dostep.WLASCICIEL,
        # Etykieta „Widoczne dla …” w nagłówku ekranów, które mają wersję gościa.
        "etykieta_widocznosci": dostep.etykieta_widocznosci(widok) if rola == dostep.WLASCICIEL else "",
        "podglad_roli": bool(getattr(settings, "NF_PODGLAD_ROLI", False)),
    }
    if ctx["podglad_roli"]:
        o = dostep.osoba(request)
        ctx["podglad_form"] = PodgladRoliForm(
            initial={"widok": f"gosc:{o.id}" if o else rola, "next": request.get_full_path()},
            osoby=mock.get_osoby_z_dostepem(),
            auto_id="podglad-%s",
        )
    return ctx
