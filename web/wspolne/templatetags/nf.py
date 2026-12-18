"""Filtry i tagi NocturneForge (ładowane globalnie przez TEMPLATES.OPTIONS.builtins)."""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django import template

register = template.Library()

NBSP = "\u00a0"


@register.filter
def pln(wartosc, miejsca: int = 2):
    """1234.5 -> „1 234,50 zł” (separator tysięcy: niełamliwa spacja)."""
    if wartosc in (None, ""):
        return "—"
    try:
        d = Decimal(str(wartosc))
    except (InvalidOperation, ValueError):
        return wartosc
    miejsca = int(miejsca)
    kwant = Decimal(1).scaleb(-miejsca) if miejsca else Decimal(1)
    d = d.quantize(kwant, rounding=ROUND_HALF_UP)
    znak = "−" if d < 0 else ""
    calosc, _, ulamek = f"{abs(d):f}".partition(".")
    grupy = []
    while len(calosc) > 3:
        grupy.insert(0, calosc[-3:])
        calosc = calosc[:-3]
    grupy.insert(0, calosc)
    tekst = NBSP.join(grupy)
    if miejsca:
        tekst += "," + ulamek
    return f"{znak}{tekst}{NBSP}zł"


@register.filter
def liczba(wartosc, miejsca: int = 0):
    """Liczba z separatorem tysięcy (spacja) i przecinkiem dziesiętnym."""
    if wartosc in (None, ""):
        return "—"
    return pln(wartosc, miejsca).removesuffix(f"{NBSP}zł")


@register.filter
def osoba_skrot(kontakt):
    """Dane innych osób w listach skrócone: „Piotr N.”."""
    imie = getattr(kontakt, "imie", "") or ""
    nazwisko = getattr(kontakt, "nazwisko", "") or ""
    return f"{imie} {nazwisko[:1]}." if nazwisko else imie


@register.filter
def maskuj(tekst, widoczne: int = 3):
    """„601200300” -> „••••••300”. Pola wrażliwe w listach."""
    if not tekst:
        return "—"
    tekst = str(tekst)
    widoczne = int(widoczne)
    return "•" * max(len(tekst) - widoczne, 3) + tekst[-widoczne:]


@register.filter
def get_item(slownik, klucz):
    try:
        return slownik.get(klucz)
    except AttributeError:
        return None


@register.filter
def procent(wartosc, calosc):
    try:
        return round(100 * float(wartosc) / float(calosc))
    except (TypeError, ValueError, ZeroDivisionError):
        return 0


@register.filter
def status_klasa(status):
    """Wartość statusu -> klasa CSS etykiety (np. „w_budowie” -> „etykieta--w_budowie”)."""
    return "etykieta--" + str(status).replace(" ", "_").lower()


@register.simple_tag(takes_context=True)
def aktualny(context, nazwa_url):
    """aria-current="page" dla linku, gdy nazwa URL pasuje do bieżącej strony."""
    request = context.get("request")
    match = getattr(request, "resolver_match", None)
    if match and match.view_name == nazwa_url:
        return 'aria-current="page"'
    return ""


@register.filter
def przypomnienie_min(minuty):
    """60 -> „1 h przed”, 1440 -> „1 dzień przed”."""
    try:
        m = int(minuty)
    except (TypeError, ValueError):
        return minuty
    if m % 10080 == 0:
        n = m // 10080
        return f"{n} tydz. przed"
    if m % 1440 == 0:
        n = m // 1440
        return f"{n} {'dzień' if n == 1 else 'dni'} przed"
    if m % 60 == 0:
        return f"{m // 60} h przed"
    return f"{m} min przed"


@register.filter
def dodaj_minuty(wartosc, minuty):
    from datetime import timedelta

    try:
        return wartosc + timedelta(minutes=int(minuty))
    except (TypeError, ValueError):
        return wartosc
