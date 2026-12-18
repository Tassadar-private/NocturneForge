"""Tokeny linków dla gości: /prezenty/g/<token>/…

Token = TimestampSigner(salt="nf-prezenty").sign(str(link.id)). Ważność sprawdzana przez max_age
równe ważności linku (w dniach). Unieważnione linki (mock.get_revoked_links()) są odrzucane
mimo poprawnego podpisu. Token daje rolę gościa wyłącznie w widokach aplikacji prezenty
(nie ustawiamy żadnych ciasteczek roli).
"""

from __future__ import annotations

from datetime import timedelta

from django.core import signing

from . import mock

SOL = "nf-prezenty"


def _signer() -> signing.TimestampSigner:
    return signing.TimestampSigner(salt=SOL)


def utworz_token(link: mock.LinkDlaGosci) -> str:
    return _signer().sign(str(link.id))


def sprawdz_token(token: str) -> mock.LinkDlaGosci | None:
    """Link dla poprawnego, aktualnego i nieunieważnionego tokenu; inaczej None."""
    signer = _signer()
    try:
        link_id = int(signer.unsign(token))  # sam podpis (bez wieku)
    except (signing.BadSignature, ValueError):
        return None
    # TODO(backend): link z bazy + lista unieważnionych.
    if link_id in mock.get_revoked_links():
        return None
    link = mock.get_guest_link(link_id)
    if link is None:
        return None
    try:
        signer.unsign(token, max_age=timedelta(days=link.waznosc_dni))
    except signing.BadSignature:  # SignatureExpired dziedziczy po BadSignature
        return None
    return link
