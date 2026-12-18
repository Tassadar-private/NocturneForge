# Zadanie: struktura folderów + frontend NocturneForge (BEZ backendu)

## Kontekst
Repozytorium: C:\Users\skalk\PycharmProjects\NocturneForge (Windows, PowerShell, Python 3.13, venv w .venv).
NocturneForge to osobisty system na VPS: interfejs WWW w Django 6.1 + HTMX, osobno FastAPI (API dla agentów),
PostgreSQL. Zależności są już przypięte w requirements/ (web.txt).

Przeczytaj przed rozpoczęciem:
- docs/stack_kontekst.md: decyzje architektoniczne, lista aplikacji Django, zasady bezpieczeństwa dla UI, ustawienia.
- docs/ekrany_modulow.md: wyciąg z diagramu projektu. Jedna sekcja = jeden moduł: elementy (ekrany, pola, decyzje)
  i przejścia między nimi. Sekcja „baza danych” opisuje encje i relacje; na niej opierasz kształt danych przykładowych.

Moduły (aplikacje Django): wspolne, kalendarz, magazyn, biblioteka, rzeczy_okresowe, wiedza, jedzenie, wycieczki,
nieruchomosc, planowanie, praca, projekty, trening, finanse, homebase, elektronika.

## Cel
Zbuduj kompletny, klikalny frontend wszystkich modułów na DANYCH PRZYKŁADOWYCH. Backend zostaw mi do napisania:
każde miejsce, w którym ma być prawdziwa logika, oznacz i opisz kontrakt.

## Zakres — ZRÓB
1. Struktura: dokończ brakujące foldery (nic nie nadpisuj, nie usuwaj). Jeśli w katalogu głównym jest calendar.py,
   NIE ruszaj go, tylko zgłoś w podsumowaniu (przesłania moduł standardowy `calendar`).
2. Projekt Django w web/: config (settings, urls), aplikacje dla wszystkich modułów (jeśli ich nie ma:
   `python manage.py startapp`). Zarejestruj je w INSTALLED_APPS. Każda aplikacja ma własny urls.py z app_name.
3. django-htmx: "django_htmx" w INSTALLED_APPS, "django_htmx.middleware.HtmxMiddleware" w MIDDLEWARE,
   `{% load django_htmx %}{% htmx_script %}` w <head> base.html, token CSRF przez hx-headers na <body>.
   Sprawdź, którą wersję htmx ładuje htmx_script (htmx.version albo plik w pakiecie django_htmx), i pisz atrybuty
   zgodne z tą wersją (htmx 2 i 4 różnią się m.in. dziedziczeniem atrybutów). Nie dodawaj CDN ani npm.
4. Layout: web/templates/base.html z nawigacją do wszystkich modułów, responsywny (telefon też), własny CSS
   w web/static/css/ bez frameworków i bez kroku budowania. Dostępność: semantyczny HTML, etykiety formularzy,
   widoczny focus, kontrast min. WCAG AA.
5. Każdy moduł: strona główna + podstrony dla gałęzi z docs/ekrany_modulow.md (listy, karty, formularze, decyzje
   jako okna dialogowe lub kroki). Partiale HTMX w templates/<modul>/partials/.
6. Kalendarz zrób najdokładniej (pełny przepływ z sekcji KALENDARZ): widok tygodnia i miesiąca; dodawanie z wyborem
   rodzaju (kilkugodzinne, jednodniowe okresowe z regułą powtarzania, kilkudniowe, całodniowe, szybkie dodanie
   z tekstu); wspólny formularz (pliki, przypomnienia, kategoria, kalendarz); edycja z wyborem zakresu dla
   cyklicznych (to / to i następne / wszystkie); przesunięcie (nowa data, +X h); usuwanie z potwierdzeniem;
   okno konfliktu (przesuń / zapisz mimo to / wstępne); wyszukiwarka (tekst, zakres dat, kategoria);
   sprawdzanie wolnych terminów z przejściem do formularza.
7. Strona „Stan agentów” w aplikacji wspolne (z sekcji AGENCI): lista agentów ze statusem działa / w budowie /
   planowany, na danych przykładowych.
8. Dane przykładowe: <modul>/mock.py z dataclassami zgodnymi z encjami z sekcji „baza danych”.
   Widoki biorą dane tylko z mock.py, przez jedną funkcję na potrzebę, np. `get_week_events(start, end)`.
9. Formularze: django.forms z walidacją pól. POST niczego nie zapisuje: zwraca partial z komunikatem
   „Zapis niezaimplementowany (backend)”.
10. Kontrakt dla backendu: BACKEND_TODO.md w katalogu głównym. Dla każdego modułu: funkcje z mock.py do zastąpienia,
    ich argumenty, zwracany kształt danych (klucze, typy) i szablony, które z nich korzystają.
    W kodzie każde takie miejsce oznacz komentarzem `# TODO(backend): ...`.
11. Testy: tests/<modul>/test_pages.py na django.test.SimpleTestCase (bez bazy): każdy URL zwraca 200,
    a każdy endpoint HTMX zwraca fragment bez <html>.

## Zakres — NIE RÓB
- Żadnych pól w models.py, żadnych własnych migracji, zapytań SQL ani połączeń z bazą.
- Nie konfiguruj bazy: DATABASES czytaj z os.environ (domyślnie silnik postgresql, puste dane logowania).
  Strony mają działać bez bazy: SESSION_ENGINE = signed_cookies, MESSAGE_STORAGE = cookie, bez @login_required.
- Nic w api/, worker/, sql/, pc_agent/, infra/, docker/ poza pustymi folderami.
- Żadnych integracji (Google, Azure, TMDB, IGDB, Steam, FCM, Claude API).
- Nie zmieniaj requirements/ i nie instaluj pakietów spoza requirements/web.txt.
- Nie twórz ani nie wypełniaj .env. SECRET_KEY z os.environ; wartość deweloperska tylko przy DEBUG.
- Nie rób commitów ani push.

## Sposób pracy
1. Najpierw pokaż plan: listę ekranów na moduł i drzewo plików, które powstaną. Poczekaj na moją akceptację.
2. Potem pracuj moduł po module: najpierw wspolne (layout, nawigacja, stan agentów), potem kalendarz, potem reszta.
3. Po każdym module uruchom testy tego modułu.

## Weryfikacja przed oddaniem
- `python web/manage.py check` bez błędów.
- Wszystkie testy z tests/ zielone (ustaw PYTHONPATH i DJANGO_SETTINGS_MODULE tak, by działały z katalogu głównego).
- `python web/manage.py runserver`: przejście po całej nawigacji bez 404/500, HTMX podmienia fragmenty.
- Podsumowanie: co powstało, co jest w BACKEND_TODO.md, wykryte problemy (np. calendar.py).
