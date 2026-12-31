"""Pomocnicze funkcje widoków: strona vs fragment HTMX, okna dialogowe, zapis-atrapa."""

from __future__ import annotations

from datetime import date, datetime

from django.conf import settings
from django.contrib import messages
from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import render

KOMUNIKAT_ZAPISU = "Zapis niezaimplementowany (backend)"


def czy_htmx(request) -> bool:
    return bool(getattr(request, "htmx", False))


def renderuj(request, strona: str, partial: str | None = None, ctx: dict | None = None, status: int = 200):
    """Pełna strona albo (dla żądania HTMX) sam fragment."""
    if partial and czy_htmx(request):
        return render(request, partial, ctx or {}, status=status)
    return render(request, strona, ctx or {}, status=status)


def fragment(request, partial: str, ctx: dict | None = None, tytul: str = ""):
    """Endpoint zwracający fragment. Bez HTMX (np. link otwarty w nowej karcie)
    fragment jest osadzany w pełnej stronie, żeby nie pokazywać gołego HTML."""
    ctx = ctx or {}
    if czy_htmx(request):
        return render(request, partial, ctx)
    return render(request, "wspolne/fragment_strona.html", {**ctx, "partial": partial, "tytul_strony": tytul})


def dialog(request, partial: str, ctx: dict | None = None, tytul: str = ""):
    """Okno dialogowe: HTMX wstawia je do <dialog id="nf-dialog">, bez HTMX pełna strona."""
    return fragment(request, partial, {**(ctx or {}), "w_dialogu": czy_htmx(request)}, tytul)


def _wartosc(v):
    if isinstance(v, bool):
        return "tak" if v else "nie"
    if isinstance(v, datetime):
        return v.strftime("%d.%m.%Y %H:%M")
    if isinstance(v, date):
        return v.strftime("%d.%m.%Y")
    if isinstance(v, (list, tuple, set)):
        return ", ".join(str(_wartosc(x)) for x in v) or "—"
    if hasattr(v, "name") and hasattr(v, "size"):  # plik
        return f"{v.name} ({max(1, v.size // 1024)} KB)"
    if v in (None, ""):
        return "—"
    return v


def podsumowanie(form) -> list[tuple[str, object]]:
    """(etykieta, wartość) z cleaned_data, z czytelnymi nazwami wyborów."""
    wynik = []
    for nazwa, pole in form.fields.items():
        if nazwa not in form.cleaned_data:
            continue
        v = form.cleaned_data[nazwa]
        wybory = dict(getattr(pole, "choices", []) or [])
        if wybory:
            if isinstance(v, (list, tuple)):
                v = [wybory.get(x, wybory.get(str(x), x)) for x in v]
            else:
                v = wybory.get(v, wybory.get(str(v), v))
        wynik.append((pole.label or nazwa, _wartosc(v)))
    return wynik


def zapis_stub(
    request,
    form,
    *,
    partial_formularza: str = "wspolne/partials/formularz.html",
    ctx: dict | None = None,
    tytul: str = "",
    po_zapisie: str | None = None,
):
    """Obsługa POST bez backendu.

    Poprawny formularz -> fragment z komunikatem „Zapis niezaimplementowany (backend)”
    i podsumowaniem danych. Błędy -> ten sam formularz z komunikatami przy polach.
    Nic nie jest zapisywane.

    po_zapisie: opcjonalny partial dołączany pod komunikatem (np. „przypomnienia, cofnij”).
    """
    ctx = {**(ctx or {}), "form": form}
    if form.is_valid():
        # TODO(backend): zapis danych z form.cleaned_data (kontrakt w BACKEND_TODO.md).
        ctx.update(
            komunikat=KOMUNIKAT_ZAPISU,
            podsumowanie=podsumowanie(form),
            po_zapisie=po_zapisie,
            wroc_url=ctx.get("wroc_url") or request.get_full_path(),
        )
        return fragment(request, "wspolne/partials/zapis_wynik.html", ctx, tytul or "Zapis")
    return fragment(request, partial_formularza, ctx, tytul or "Formularz")


def po_zapisie(request, tekst: str, cel: str):
    """Po prawdziwym zapisie: komunikat i przejście na adres `cel` (HTMX: HX-Redirect)."""
    messages.success(request, tekst)
    if czy_htmx(request):
        odp = HttpResponse(status=200)
        odp["HX-Redirect"] = cel
        return odp
    return HttpResponseRedirect(cel)


def formularz_w_dialogu(request, form, tytul: str, *, zapisz=None, cel: str = ""):
    """GET: okno z formularzem. POST z bazą: zapisz(cleaned_data) zwraca komunikat, potem przejście na `cel`.
    POST bez bazy albo bez `zapisz`: atrapa zapisu. Błędy: ten sam formularz z komunikatami."""
    if request.method != "POST":
        return dialog(request, "wspolne/partials/form_dialog.html", {"form": form, "tytul": tytul}, tytul)
    if zapisz and settings.NF_BAZA and form.is_valid():
        return po_zapisie(request, zapisz(form.cleaned_data), cel)
    return zapis_stub(request, form, ctx={"w_dialogu": czy_htmx(request)}, tytul=tytul)


def usuwanie_w_dialogu(request, obiekt, tytul: str, tresc: str, *, cel: str, blokada: str = ""):
    """GET: pytanie o potwierdzenie. POST: usuwa rekord z bazy. Niepusta `blokada` mówi, dlaczego nie można."""
    if request.method == "POST" and not blokada:
        nazwa = str(obiekt)
        obiekt.delete()
        return po_zapisie(request, f"Usunięto: {nazwa}.", cel)
    return dialog(request, "wspolne/partials/usun_dialog.html",
                  {"tytul": tytul, "tresc": tresc, "blokada": blokada}, tytul)


def tylko_z_baza() -> None:
    """404 bez bazy: przykładowych danych nie da się zmienić ani usunąć."""
    if not settings.NF_BAZA:
        raise Http404


def albo_404(obiekt):
    if obiekt is None:
        raise Http404("Nie ma takiego elementu w danych przykładowych.")
    return obiekt


def buduj_drzewo(elementy, rodzic=None, klucz_rodzica="rodzic_id"):
    """Płaska lista z rodzic_id -> [{"lok": element, "dzieci": [...]}]."""
    return [
        {"lok": e, "dzieci": buduj_drzewo(elementy, e.id, klucz_rodzica)}
        for e in elementy
        if getattr(e, klucz_rodzica) == rodzic
    ]
