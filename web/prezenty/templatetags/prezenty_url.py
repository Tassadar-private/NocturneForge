"""{% purl 'pozycja' p.id %} — adres widoku gościa z zachowaniem tokenu.

Gdy w kontekście jest `token` (strona otwarta linkiem /prezenty/g/<token>/…), zwraca adres
prezenty:g_<nazwa> z tokenem; inaczej zwykły prezenty:<nazwa>.
"""

from django import template
from django.urls import reverse

register = template.Library()


@register.simple_tag(takes_context=True)
def purl(context, nazwa, *args):
    token = context.get("token")
    if token:
        return reverse(f"prezenty:g_{nazwa}", args=[token, *args])
    return reverse(f"prezenty:{nazwa}", args=args)
