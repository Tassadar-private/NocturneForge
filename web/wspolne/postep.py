"""Plan budowy backendu z odhaczaniem postępu (szuflada „Plan budowy”, tylko właściciel).

Kolejność: etap 0, moduł wspolne, moduły w kolejności heksów na starcie (nav.MODULY), potem etapy 2–4.
Kroki modułów powstają z ich kontraktu: każda struktura danych (dataclass) i funkcja z mock.py oraz każdy
formularz z forms.py to osobny krok — plan sam się aktualizuje, gdy kontrakt się zmienia.
Stan (zbiór id odhaczonych kroków) leży w pliku settings.NF_POSTEP_PLIK (domyślnie lokalne/postep_budowy.json,
poza Gitem) — bez bazy danych. TODO(backend): przenieść do tabeli, gdy baza będzie gotowa.
"""

from __future__ import annotations

import dataclasses
import importlib
import inspect
import json
import os
import re
import tempfile
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from django import forms as dj_forms
from django.conf import settings

from .nav import MODULY


@dataclass(frozen=True)
class Krok:
    id: str
    nazwa: str
    kod: str = ""  # nazwa w kodzie (funkcja, klasa), pokazywana jako <code>


@dataclass(frozen=True)
class Sekcja:
    nazwa: str
    kroki: tuple[Krok, ...]


@dataclass
class Grupa:
    id: str
    nazwa: str
    sekcje: list[Sekcja]
    numer: int | None = None  # numer heksu (moduły), None dla etapów
    zrobione: int = 0
    procent: int = 0
    stan: dict = field(default_factory=dict)  # id kroku -> bool

    @property
    def kroki(self) -> list[Krok]:
        return [k for s in self.sekcje for k in s.kroki]


def _s(nazwa: str, *kroki: tuple[str, str]) -> Sekcja:
    return Sekcja(nazwa, tuple(Krok(i, n) for i, n in kroki))


# ------------------------------------------------------------------ etapy (spisane ręcznie)

ETAP_0 = [
    _s("Baza danych",
       ("etap0.docker", "Docker Desktop zainstalowany i uruchomiony"),
       ("etap0.compose", "docker/compose.dev.yml: PostgreSQL z rozszerzeniem pgvector"),
       ("etap0.zmienne", "Zmienne środowiskowe bazy (DB_*) lokalnie, bez .env w repo"),
       ("etap0.polaczenie", "Django łączy się z bazą (manage.py check --database default)"),
       ("etap0.migrate", "migrate: tabele wbudowane (auth, sessions, admin)"),
       ("etap0.backup", "Skrypt kopii lokalnej (pg_dump) i próba odtworzenia")),
    _s("Konta i dostęp",
       ("etap0.superuser", "Konto właściciela (createsuperuser)"),
       ("etap0.grupy", "Grupy rodzina i znajomi (migracja danych)"),
       ("etap0.przydzialy", "Model przydziałów modułów dla osób (moduły, ważne do)"),
       ("etap0.rola", "dostep.rola() czyta request.user i grupy zamiast sesji z pliku"),
       ("etap0.logowanie", "Logowanie przez authenticate() / login()"),
       ("etap0.konto_plik", "Usunąć wspolne/konto.py i lokalne konto z pliku"),
       ("etap0.axes", "django-axes: limit prób logowania i blokada"),
       ("etap0.sesje", "Decyzja: sesje w podpisanych ciasteczkach czy w bazie"),
       ("etap0.dostepy", "Ekran Dostępy zapisuje osoby i przydziały w bazie"),
       ("etap0.podglad", "Podgląd roli zostaje tylko w trybie DEBUG")),
    _s("Testy",
       ("etap0.testy_baza", "Baza testowa i TestCase tam, gdzie testy czytają bazę"),
       ("etap0.testy_dostep", "Macierz dostępu przechodzi na prawdziwych kontach")),
]

ETAP_2 = [
    _s("Bezpieczeństwo",
       ("etap2.szyfrowanie", "Szyfrowanie pól wrażliwych (cryptography)"),
       ("etap2.sekrety", "Sekrety w Secret Manager (SECRET_KEY, baza, klucz szyfrowania)"),
       ("etap2.debug", "DEBUG=False, ALLOWED_HOSTS, CSRF_TRUSTED_ORIGINS"),
       ("etap2.https", "HSTS, bezpieczne ciasteczka, przekierowanie na HTTPS"),
       ("etap2.zaproszenia", "Limit zgłoszeń i antyspam w publicznym zaproszeniu"),
       ("etap2.naglowki", "Sprawdzenie nagłówków bezpieczeństwa (CSP, Referrer-Policy)")),
    _s("Wdrożenie",
       ("etap2.dockerfile", "Dockerfile aplikacji web (gunicorn, whitenoise)"),
       ("etap2.compose", "Compose produkcyjny: web, PostgreSQL, Caddy"),
       ("etap2.caddy", "Caddyfile: HTTPS, tylko port 443"),
       ("etap2.vps", "VPS (Compute Engine) i firewall"),
       ("etap2.domena", "Domena i DNS"),
       ("etap2.migracje", "Migracje i collectstatic przy wdrożeniu")),
    _s("Utrzymanie",
       ("etap2.kopie", "Automatyczne kopie bazy poza serwerem"),
       ("etap2.odtworzenie", "Próba odtworzenia z kopii"),
       ("etap2.logi", "Logi i powiadomienie o awarii"),
       ("etap2.aktualizacje", "Procedura aktualizacji (pull, build, migrate, restart)")),
]

ETAP_3 = [
    _s("Worker",
       ("etap3.prefect", "Prefect: serwer i worker w Compose"),
       ("etap3.google_oauth", "Google: OAuth i przechowywanie tokenów"),
       ("etap3.google_pobieranie", "Kalendarz Google → NocturneForge (sync_token)"),
       ("etap3.google_wysylanie", "NocturneForge → Kalendarz Google (etag, konflikty)"),
       ("etap3.oferty", "Oferty pracy (scraping, bs4)"),
       ("etap3.tmdb", "TMDB: filmy i seriale do Biblioteki"),
       ("etap3.igdb", "IGDB: gry do Biblioteki"),
       ("etap3.steam", "Steam: biblioteka gier"),
       ("etap3.places", "Places: miejsca do Wycieczek"),
       ("etap3.azure_ocr", "Azure Document Intelligence: paragony do Magazynu i Finansów"),
       ("etap3.azure_blob", "Azure Blob: pliki i załączniki")),
    _s("API",
       ("etap3.api_szkielet", "FastAPI: szkielet, połączenie z bazą (SQLAlchemy Core)"),
       ("etap3.api_auth", "Uwierzytelnianie tokenem dla agentów i telefonu"),
       ("etap3.api_kalendarz", "Router kalendarza"),
       ("etap3.api_magazyn", "Router magazynu i listy zakupów"),
       ("etap3.api_pozostale", "Routery pozostałych modułów"),
       ("etap3.api_docs", "Dokumentacja API niedostępna publicznie")),
    _s("Telefon",
       ("etap3.pwa", "PWA: manifest i service worker"),
       ("etap3.fcm", "Push przez FCM HTTP v1 (google-auth + httpx)"),
       ("etap3.push_tresc", "Powiadomienia bez szczegółów wrażliwych"),
       ("etap3.push_ustawienia", "Ustawienia: które przypomnienia wysyłać")),
]

ETAP_4 = [
    _s("Claude i agenci",
       ("etap4.klient", "Klient Claude API po stronie serwera"),
       ("etap4.szybkie", "Szybkie dodawanie z tekstu (parse_quick_text) przez model"),
       ("etap4.mcp", "Serwer MCP NocturneForge: narzędzia do modułów"),
       ("etap4.agenci", "Agenci i ich status na stronie „Stan agentów”"),
       ("etap4.rag", "RAG: pgvector i sentence-transformers"),
       ("etap4.obserwacja", "Śledzenie wywołań (Phoenix) i limity kosztów")),
    _s("Agent przepisów na PC",
       ("etap4.sqlserver", "SQL Server Express i ODBC Driver"),
       ("etap4.tsql", "Schemat przepisów w T-SQL (sql/tsql)"),
       ("etap4.pc_agent", "pc_agent: odczyt pyodbc / SQLAlchemy"),
       ("etap4.pc_wysylka", "Wysyłka na VPS przez HTTPS z tokenem"),
       ("etap4.pc_harmonogram", "Uruchamianie z Harmonogramu zadań Windows")),
    _s("ML i nauka",
       ("etap4.dane", "Zbiory danych z bazy do analiz"),
       ("etap4.prognozy", "Prognozy (osobny venv nixtla)"),
       ("etap4.mlflow", "MLflow w osobnym kontenerze"),
       ("etap4.evidently", "Raporty dryfu (Evidently, osobny kontener)"),
       ("etap4.spark", "Nauka PySpark (osobny venv)")),
]

# Moduły z widokiem gościa — dostają krok testów wycieku na prawdziwych danych.
Z_WIDOKIEM_GOSCIA = {"kalendarz", "biblioteka", "jedzenie", "wiedza", "prezenty"}
# Funkcje bez komentarza TODO(backend), które i tak są kontraktem (pomocnicze pomijamy).
_PREFIKS_KONTRAKTU = re.compile(r"^(get|search|check|find|propose|parse|list)_")


def _skroc(tekst: str, ile: int = 90) -> str:
    tekst = " ".join(tekst.split()).rstrip(".")
    return tekst if len(tekst) <= ile else tekst[:ile - 1].rstrip(" ,;:") + "…"


def _komentarz_nad(mock, obj) -> str:
    """Treść komentarza „# TODO(backend): …” tuż nad definicją (bez znacznika)."""
    linie = inspect.getsource(mock).splitlines()
    nr = inspect.getsourcelines(obj)[1] - 1
    zebrane = []
    for linia in reversed(linie[max(0, nr - 4):nr]):
        linia = linia.strip()
        if not linia.startswith("#"):
            break
        zebrane.insert(0, linia.lstrip("# "))
    tekst = " ".join(zebrane)
    tekst = re.sub(r"^TODO\(backend\):?\s*", "", tekst)
    return re.sub(r"^[\w.]+\.mock\.\w+\([^)]*\)\s*[—-]?\s*", "", tekst)


def _opis_struktury(klasa) -> str:
    doc = inspect.getdoc(klasa) or ""
    if doc and not doc.startswith(f"{klasa.__name__}("):  # własny docstring, nie podpis z @dataclass
        return _skroc(doc.splitlines()[0])
    pola = [f.name for f in dataclasses.fields(klasa)]
    return _skroc("Pola: " + ", ".join(pola))


def _opis_funkcji(mock, fn) -> str:
    doc = (inspect.getdoc(fn) or "").strip()
    if doc:
        return _skroc(doc.splitlines()[0])
    komentarz = _komentarz_nad(mock, fn)
    if komentarz:
        return _skroc(komentarz)
    argumenty = [n for n in inspect.signature(fn).parameters]
    return "Argumenty: " + ", ".join(argumenty) if argumenty else "Bez argumentów"


def _opis_formularza(klasa) -> str:
    doc = inspect.cleandoc(klasa.__dict__.get("__doc__") or "")  # tylko własny docstring, nie odziedziczony
    if doc:
        return _skroc(doc.splitlines()[0])
    return _skroc("Pola: " + ", ".join(klasa.base_fields))


def _czy_kontrakt(mock, nazwa: str, fn) -> bool:
    if _PREFIKS_KONTRAKTU.match(nazwa):
        return True
    linie = inspect.getsource(mock).splitlines()
    nr = inspect.getsourcelines(fn)[1] - 1
    return "TODO(backend)" in "\n".join(linie[max(0, nr - 4):nr + 1]) or "TODO(backend)" in (inspect.getdoc(fn) or "")


def _sekcje_modulu(app: str) -> list[Sekcja]:
    mock = importlib.import_module(f"{app}.mock")
    form_mod = importlib.import_module(f"{app}.forms")

    def wlasne(mod, test):
        return [(n, o) for n, o in inspect.getmembers(mod)
                if getattr(o, "__module__", None) == mod.__name__ and not n.startswith("_") and test(o)]

    struktury = wlasne(mock, lambda o: inspect.isclass(o) and dataclasses.is_dataclass(o))
    funkcje = [(n, o) for n, o in wlasne(mock, inspect.isfunction) if _czy_kontrakt(mock, n, o)]
    formularze = wlasne(form_mod, lambda o: inspect.isclass(o) and issubclass(o, dj_forms.BaseForm))
    # Klasy bazowe i domieszki (WspolnyFormularz, LokalizacjaPola…) nie są osobnym zapisem: liczymy tylko *Form.
    formularze = [(n, o) for n, o in formularze if n.endswith("Form")]
    po_kolei = lambda pary: sorted(pary, key=lambda p: inspect.getsourcelines(p[1])[1])  # noqa: E731

    sekcje = [Sekcja("Przygotowanie", (
        Krok(f"{app}.kontrakt", "Przeczytać sekcję modułu w BACKEND_TODO.md"),
        Krok(f"{app}.services", "Utworzyć services.py (te same nazwy i typy co mock.py)"),
    ))]
    if struktury:
        sekcje.append(Sekcja("Dane — model w bazie albo struktura z services.py", tuple(
            Krok(f"{app}.s.{n}", _opis_struktury(o), kod=n) for n, o in po_kolei(struktury))))
    sekcje.append(Sekcja("Migracje", (
        Krok(f"{app}.migracje", "makemigrations i migrate"),
        Krok(f"{app}.admin", "Modele zarejestrowane w admin.py"),
        Krok(f"{app}.dane_startowe", "Dane startowe / fixture do testów"),
    )))
    if funkcje:
        sekcje.append(Sekcja("Funkcje (services.py)", tuple(
            Krok(f"{app}.f.{n}", _opis_funkcji(mock, o), kod=f"{n}()") for n, o in po_kolei(funkcje))))
    if formularze:
        sekcje.append(Sekcja("Zapis formularzy", tuple(
            Krok(f"{app}.form.{n}", _opis_formularza(o), kod=n) for n, o in po_kolei(formularze))))
    koniec = [
        Krok(f"{app}.widoki", "views.py korzysta z services.py zamiast mock.py"),
        Krok(f"{app}.testy_services", "Testy funkcji services.py (TestCase z bazą)"),
        Krok(f"{app}.testy_stron", f"Testy stron przechodzą (tests/{app}/)"),
    ]
    if app in Z_WIDOKIEM_GOSCIA:
        koniec.append(Krok(f"{app}.testy_wycieku", "Testy wycieku widoku gościa na prawdziwych danych"))
    koniec.append(Krok(f"{app}.sprzatanie", "Usunąć z mock.py to, czego już nic nie używa"))
    sekcje.append(Sekcja("Na koniec", tuple(koniec)))
    return sekcje


@lru_cache(maxsize=1)
def _definicja() -> tuple[tuple[str, str, int | None, tuple[Sekcja, ...]], ...]:
    """Struktura planu (bez stanu), liczona raz na proces."""
    grupy = [("etap0", "Etap 0 · fundament", None, tuple(ETAP_0)),
             ("wspolne", "Wspólne (start, przypomnienia, kontakty)", None, tuple(_sekcje_modulu("wspolne")))]
    for nr, m in enumerate(MODULY, start=1):
        grupy.append((m.app, m.nazwa, nr, tuple(_sekcje_modulu(m.app))))
    grupy += [("etap2", "Etap 2 · internet", None, tuple(ETAP_2)),
              ("etap3", "Etap 3 · automatyzacja", None, tuple(ETAP_3)),
              ("etap4", "Etap 4 · AI i reszta", None, tuple(ETAP_4))]
    return tuple(grupy)


def _grupy_planu() -> list[Grupa]:
    return [Grupa(id_, nazwa, list(sekcje), numer) for id_, nazwa, numer, sekcje in _definicja()]


@lru_cache(maxsize=1)
def wszystkie_id() -> frozenset[str]:
    return frozenset(k.id for g in _grupy_planu() for k in g.kroki)


def _plik() -> Path | None:
    p = getattr(settings, "NF_POSTEP_PLIK", None)
    return Path(p) if p else None


def wczytaj() -> set[str]:
    p = _plik()
    if not p or not p.is_file():
        return set()
    try:
        dane = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    return {i for i in dane.get("zrobione", []) if isinstance(i, str)} & wszystkie_id()


def zapisz(zrobione: set[str]) -> None:
    """Zapis atomowy (plik tymczasowy + zamiana), tylko znane id."""
    p = _plik()
    if not p:
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    dane = json.dumps({"zrobione": sorted(zrobione & wszystkie_id())}, ensure_ascii=False, indent=2)
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=".postep-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(dane)
        os.replace(tmp, p)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def plan(zrobione: set[str] | None = None) -> dict:
    """Kontekst szablonu: grupy z liczbą zrobionych kroków i postęp całości."""
    zrobione = wczytaj() if zrobione is None else zrobione
    grupy = _grupy_planu()
    wszystkich = gotowych = 0
    for g in grupy:
        kroki = g.kroki
        g.stan = {k.id: k.id in zrobione for k in kroki}
        g.zrobione = sum(g.stan.values())
        g.procent = round(100 * g.zrobione / len(kroki)) if kroki else 100
        wszystkich += len(kroki)
        gotowych += g.zrobione
    nastepna = next((g for g in grupy if g.zrobione < len(g.kroki)), None)
    return {
        "grupy": grupy,
        "zrobione": zrobione,
        "gotowych": gotowych,
        "wszystkich": wszystkich,
        "procent": round(100 * gotowych / wszystkich) if wszystkich else 0,
        "nastepna": nastepna,
    }
