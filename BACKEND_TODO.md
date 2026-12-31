# BACKEND_TODO — kontrakt frontendu NocturneForge

Frontend (Django 6.1 + htmx 2.0.10) działa wyłącznie na danych przykładowych z `web/<modul>/mock.py`.
Backend zastępuje **funkcje publiczne z `mock.py`** — widoki nie sięgają do danych inaczej.
Każde takie miejsce jest oznaczone w kodzie komentarzem `# TODO(backend): ...`
(w szablonach: `{% comment %}TODO(backend): ...{% endcomment %}`).

## Zasady wspólne

- **Kształt danych**: funkcje zwracają dataclassy z `mock.py` (albo obiekty o tych samych atrybutach,
  np. instancje modeli Django). Szablony czytają tylko atrybuty wymienione niżej.
- **Daty**: `datetime` zawsze *aware* (strefa `Europe/Warsaw`), `date` bez strefy. Kwoty: `Decimal`.
- **Zapis**: każdy POST przechodzi przez `wspolne.utils.zapis_stub(request, form, ...)`.
  Dziś zwraca fragment „Zapis niezaimplementowany (backend)” z podsumowaniem `form.cleaned_data`.
  Backend podmienia ciało gałęzi `if form.is_valid():` (zapis + ewentualny `messages`/redirect albo fragment wyniku).
  Formularz z błędami wraca jako fragment z komunikatami przy polach (status 200, żeby htmx podmienił treść).
- **HTMX**: endpointy fragmentów zwracają HTML bez `<html>`; bez nagłówka `HX-Request` ten sam fragment
  jest osadzany w pełnej stronie (`wspolne/fragment_strona.html`). Okna dialogowe trafiają do `#nf-dialog-body`.
- **Dane wrażliwe** (leki, najemcy, kontakty, finanse, dokumenty): w listach skracane filtrami `osoba_skrot`, `maskuj`;
  powiadomienia bez szczegółów (np. bez nazwy leku).
- **Dostęp**: każde żądanie sprawdza `wspolne.middleware.DostepMiddleware` według rejestru w `wspolne/dostep.py`
  („domyślnie odmów”). Role i osoby pochodzą z bazy, gdy ustawiono `DB_NAME` (`settings.NF_BAZA`) — sekcja [Dostęp](#dostęp).
- **Ustawienia**: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DB_ENGINE/DB_NAME/DB_USER/DB_PASSWORD/DB_HOST/DB_PORT`
  z os.environ. Sesje: `signed_cookies`, komunikaty: `cookie` — do zmiany po podłączeniu bazy, jeśli trzeba.

## Uruchamianie

```powershell
$env:DJANGO_DEBUG="1"; .venv\Scripts\python.exe web\manage.py runserver
```

```powershell
$env:PYTHONPATH="web;."; $env:DJANGO_SETTINGS_MODULE="config.settings"; $env:DJANGO_DEBUG="1"; .venv\Scripts\python.exe -m django test tests
```

## Spis modułów

- [wspolne](#wspolne) (w tym [Dostęp](#dostęp))
- [prezenty](#prezenty)
- [kalendarz](#kalendarz)
- [planowanie](#planowanie)
- [rzeczy_okresowe](#rzeczy_okresowe)
- [magazyn](#magazyn)
- [jedzenie](#jedzenie)
- [trening](#trening)
- [finanse](#finanse)
- [praca](#praca)
- [wiedza](#wiedza)
- [biblioteka](#biblioteka)
- [projekty](#projekty)
- [wycieczki](#wycieczki)
- [nieruchomosc](#nieruchomosc)
- [homebase](#homebase)
- [elektronika](#elektronika)

## Uwagi przekrojowe

- **Elektronika**: sekcja „baza danych” nie opisuje encji tego modułu — w `elektronika/mock.py` zaproponowano URZADZENIE, CZYNNOSC_SERWISOWA, PROJEKT_DIY, POZYCJA_WISHLISTY (do potwierdzenia).
- **Lista zakupów** jest wspólna dla Magazynu i Jedzenia, ale dziś każdy moduł ma własną funkcję mock — backend powinien dać jedno źródło.
- **Kontekst `zapis_stub`** zajmuje klucze `komunikat`, `podsumowanie`, `po_zapisie`, `wroc_url`, `uwaga_zapisu` — nie używać ich w partialach dołączanych po zapisie.
- **Wyliczenia uproszczone** (netto z brutto w Pracy, przeliczenia makro w Jedzeniu, rozwinięcie reguły powtarzania w Kalendarzu, rozpoznawanie szybkiego dodania) to atrapy oznaczone `TODO(backend)`.
- **„Cofnij”** po zapisie jest wyłączonym przyciskiem do czasu bufora operacji w backendzie.

---

## wspolne

Encje: UZYTKOWNIK, KONTAKT, LOKALIZACJA, PRZYPOMNIENIE, DOKUMENT, KATEGORIA, REJESTR_HASHY + status agentów.

| Funkcja (`wspolne/mock.py`) | Argumenty | Zwraca | Szablony |
| --- | --- | --- | --- |
| `get_agents()` | — | `list[Agent]`: `slug: str, nazwa: str, status: "dziala"\|"w_budowie"\|"planowany", opis: str, zrodla: list[str], przekazuje_do: list[str], ostatnie_uruchomienie: datetime\|None, kroki: list[str]` | `wspolne/agenci.html`, `partials/agenci_lista.html` |
| `get_agent(slug)` | `slug: str` | `Agent \| None` (None → 404) | `partials/agent_dialog.html` |
| `get_hash_registry(limit=10)` | `limit: int` | `list[WpisRejestruHashy]`: `sha256: str (skrócony do wyświetlenia), nazwa: str, lokalizacja_w_chmurze: str, data: datetime, zgodny: bool` | `wspolne/agenci.html` |
| `get_contacts(rola=None)` | `rola: str\|None` | `list[Kontakt]`: `id: int, imie, nazwisko, rola, email, telefon: str` | używane przez moduły (magazyn, homebase, nieruchomość, praca) |
| `get_locations()` | — | `list[Lokalizacja]`: `id: int, nazwa: str, rodzic_id: int\|None, poziom: "dom"\|"pokoj"\|"szafa"\|"polka", kod_qr: str` (płasko; drzewo buduje `utils.buduj_drzewo`) | `wspolne/lokalizacje.html`, `partials/drzewo_lokalizacji.html`, `drzewo_wezel.html` |
| `get_categories(modul)` | `modul: str` (app_name) | `list[Kategoria]`: `id: int, modul: str, nazwa: str, kolor: str` (kolor ∈ niebieski, zielony, zolty, czerwony, fioletowy, szary, pomaranczowy, turkusowy → klasy CSS `kat--<kolor>`) | kalendarz, finanse, rzeczy okresowe, magazyn |
| `get_upcoming_reminders(limit=12)` | `limit: int` | `list[Przypomnienie]` posortowane rosnąco po `kiedy`, najwyżej `limit` pozycji: `id: int, modul: str, tytul: str (bez danych wrażliwych), kiedy: datetime, kanal: str` | `wspolne/start.html` |

**Zrobione w bazie** (`wspolne/services.py`, modele `Kategoria`, `Kontakt`, `Lokalizacja`, migracje 0003 i 0004): `get_categories`, `get_contacts`,
`get_locations`, a do tego `get_contact(id)`, `get_location(id)`, `sciezki_lokalizacji()`. Bez bazy te same funkcje zwracają dane z `mock.py`.
Zmiany: `/kategorie/` (link w szufladzie konta), HomeBase › Kontakty, HomeBase › Pokoje i schowki. Bez bazy zmiana i usuwanie dają 404.
- Moduł przechodzi z `wspolne.mock` na `wspolne.services` dopiero razem ze swoimi danymi: przykładowe dane wskazują numery przykładowych kontaktów, miejsc i kategorii.
- Klucze obce z modułów: `on_delete=PROTECT`; wtedy okna usuwania w HomeBase i Kategoriach muszą pokazać blokadę zamiast błędu (`usuwanie_w_dialogu(blokada=…)`).
- Nadal przykładowe: przypomnienia (nie mają źródła, dopóki moduły nie są w bazie; pierwszy będzie Kalendarz), dokumenty (potrzebują miejsca na pliki), agenci i rejestr hashy (etapy 3 i 4).

Pomocnicze (nie backend): `sciezka_lokalizacji(lok_id)` — buduje „Mieszkanie › Kuchnia › …” z `get_locations()`.

| `get_osoby_z_dostepem()` | — | `list[Osoba]`: `id: int, nazwa: str, grupa: "rodzina"\|"znajomi", moduly_dodatkowe: frozenset[str] (app_name), wazne_do: date\|None` (None = bezterminowo; `wygasla` liczone z daty) | `wspolne/dostepy.html`, przełącznik podglądu, etykieta „Widoczne dla: …” |
| `get_osoba(id)` | `id: int` | `Osoba \| None` | `dostep.osoba()`, `dostepy_*` |

Widoki: `""` start (anonim: wizytówka `start_anonim.html`; gość: heksy dostępnych modułów bez przypomnień; właściciel: wszystko),
`agenci/` (`?status=` filtr, fragment `#agenci-lista`), `agenci/lista/` (fragment do szuflady „Stan agentów”, ładowany raz przy pierwszym otwarciu),
`agenci/<slug>/` (okno), `lokalizacje/`, `dostepy/` (+ `dostepy/dodaj/`, `dostepy/<id>/zapisz/`, `dostepy/<id>/usun/`),
`podglad-roli/` (POST, tylko przy `NF_PODGLAD_ROLI`), `robots.txt` (`Disallow: /`).

---

### wspolne — logowanie

| Adres | Metoda | Formularz | Dziś (frontend) | Do zrobienia w backendzie |
|---|---|---|---|---|
| `/logowanie/` (`wspolne:logowanie`) | GET / POST (HTMX i bez) | `wspolne.forms.LogowanieForm`: `login` (≤150), `haslo` (≤128, nigdy nie wraca w odpowiedzi), `zapamietaj: bool`, `next` (ukryte) | **Z bazą**: konta Django (`wspolne/osoby.py`: `authenticate()` + `login()`), login bez rozróżniania wielkości liter lub e-mail, sesja w bazie, django-axes: 5 błędnych prób na parę (login, adres) = 15 minut przerwy. **Bez bazy**: lokalne konto z pliku (`wspolne/konto.py`). `zapamietaj` = 30 dni, inaczej do zamknięcia przeglądarki; powrót na bezpieczny `?next=` (HTMX: `HX-Redirect`) | Usunąć `wspolne/konto.py`, gdy każde wdrożenie będzie miało bazę. Za Caddy ustawić prawdziwy adres klienta dla axes (etap 2) |
| `/wylogowanie/` (`wspolne:wylogowanie`) | POST | — | `logout()` (bez bazy: `session.flush()`), usuwa ciasteczka podglądu, przekierowanie na start | — |

Szablony: `base.html` (szuflada `#szuflada-logowania`, uchwyt `[data-nf-szuflada]` z loginem po zalogowaniu, przycisk „Wyloguj”), `wspolne/logowanie.html`, `wspolne/partials/logowanie_form.html`. Formularz trafia do każdej strony przez context processor `wspolne.context_processors.nawigacja` (`logowanie_form`, `zalogowany_jako`).

---

### wspolne — „Plan budowy” (tylko właściciel)

`/plan-budowy/` (`wspolne:plan_budowy`; HTMX → sam formularz) i `/plan-budowy/zapisz/` (POST, `wspolne:plan_budowy_zapisz`, pole `zrobione` wielokrotne).
Szuflada `#szuflada-planu` (przycisk w prawym dolnym rogu), treść ładowana przy każdym otwarciu.
Plan (etap 0, `wspolne`, moduły w kolejności `nav.MODULY`, etapy 2–4; ok. 750 kroków) definiuje `wspolne/postep.py`: kroki modułów powstają z kontraktu — każda dataclass i funkcja kontraktu z `mock.py` (z `TODO(backend)` albo `get_/search_/check_/find_/propose_/parse_`) i każdy `*Form` z `forms.py`, plus stałe kroki (services.py, migracje, admin, testy); etapy są spisane ręcznie. Zmiana nazwy funkcji zmienia id kroku, więc jej odhaczenie przepada; stan to zbiór id
w pliku `settings.NF_POSTEP_PLIK` (domyślnie `lokalne/postep_budowy.json`, poza Gitem, zapis atomowy, nieznane id pomijane).
TODO(backend): opcjonalnie przenieść stan do tabeli (np. `KrokPlanu(id, zrobione_at)`), gdy baza będzie gotowa.

---

### wspolne — „Dla rekrutera”

`/o-projekcie/` (`wspolne:o_projekcie`, dla każdego) i szuflada `#szuflada-rekrutera` w `base.html` (skrót: `wspolne/partials/rekruter_skrot.html`).
Bez danych z `mock.py` i bez danych użytkownika — tylko opis architektury. Liczby (moduły, nazwane URL-e, szablony, testy) liczy
`wspolne.views._liczby_projektu()` z kodu (`lru_cache`); liczba testów znika, gdy obraz produkcyjny nie zawiera katalogu `tests/`.
Do zrobienia w backendzie: nic poza utrzymaniem tekstu w zgodzie ze stanem prac (sekcja „Stan prac”).

---

### Dostęp

Pliki: `web/wspolne/dostep.py` (rejestr + funkcje ról), `web/wspolne/middleware.py` (`DostepMiddleware`, po `HtmxMiddleware`),
`templates/403.html`, `templates/wspolne/dostepy.html`, `wspolne/partials/{przyznania_form,dostepy_usun,form_dialog}.html`.

**Role**: `anonim` < `gosc` (grupy `rodzina`, `znajomi`) < `wlasciciel`. Zasada: **domyślnie odmów** — widok bez wpisu w rejestrze jest tylko dla właściciela.

| Element rejestru | Wartość dziś | Znaczenie |
|---|---|---|
| `GOSC_ZAWSZE` | `{"prezenty", "kalendarz"}` | moduły każdego gościa |
| `DO_PRZYZNANIA` | `{"biblioteka", "jedzenie", "wiedza"}` | moduły z gotowym widokiem gościa; tylko je można imiennie przyznać (przyznanie innego modułu nic nie daje, formularz go odrzuca) |
| `WIDOKI_GOSCIA[app]` | prezenty: `index, pozycja, kupuje, cofnij, nie_wiem, mam, pomysly`; kalendarz: `index, miesiac`; biblioteka: `index, polecanie`; jedzenie: `index, przepisy, przepis`; wiedza: `index, certyfikat` | które widoki modułu mają wersję gościa; reszta modułu tylko właściciel |
| `DLA_WSZYSTKICH` | `wspolne:index, logowanie, wylogowanie, robots, podglad_roli, o_projekcie, kalendarz:sprawdz, kalendarz:zaproszenie` | także anonim (start niezalogowanego: dwa panele — Kalendarz → sprawdzenie terminu i zaproszenie, Prezenty → logowanie gościa) |
| `PREFIKS_TOKENU` | `prezenty:g_` | linki gości do prezentów; token sprawdza widok, rola gościa obowiązuje tylko w `prezenty` |

Odpowiedzi middleware: anonim na stronie chronionej → `302 /logowanie/?next=…` (HTMX: `200` + `HX-Redirect`); gość bez dostępu → `403` z `403.html` (bez szczegółów); gość z wygasłym dostępem = gość bez dodatkowych modułów.

**Etap 0 (zrobiony, tryb z bazą `settings.NF_BAZA`)**

- Baza na laptopie: `bash skrypty/baza.sh start` (PostgreSQL 18 + pgvector z `docker/compose.dev.yml`, hasło losowane do `lokalne/baza.env`, migracje, konto właściciela). Kopia: `kopia`, sprawdzenie kopii: `proba`, przywrócenie: `odtworz PLIK`. Strona: `strona` (port 8002).
- Bez `DB_NAME` wszystko działa jak wcześniej: konto z pliku, przykładowe osoby z `mock.py`, POST-y tylko z komunikatem.
- `dostep.rola()`: superuser → `wlasciciel`; członek grupy `rodzina` lub `znajomi` → `gosc`; konto bez grupy → `anonim`. Grupy tworzy migracja `wspolne/0002_grupy`.
- `models.Osoba` (konto, `wazne_do`) i `models.Przydzial` (osoba, moduł); odczyt i zapis w `wspolne/osoby.py`. Widoki dostają nadal `mock.Osoba`.
- Ekran „Dostępy” zapisuje: dodanie (konto bez hasła), przydziały, hasło (`/dostepy/<id>/haslo/`), usunięcie. Zmiana hasła i usunięcie wylogowują osobę wszędzie.
- Kilka osób naraz: `python web/manage.py dodaj_osobe IMIĘ [IMIĘ ...] --grupa rodzina|znajomi`. Imion nie zapisujemy w repozytorium.
- Podgląd roli: tylko `DEBUG`, a z bazą dodatkowo tylko dla zalogowanego właściciela.
- Testy: tryb bez bazy zawsze, prawdziwe konta (`tests/wspolne/test_konta_baza.py`) gdy ustawiono `DB_NAME`.

Zasada dla nowych modułów:
- Nowy moduł dla gości: najpierw widok gościa (osobny szablon `templates/<modul>/gosc/…` i osobna funkcja mock z okrojoną dataclass), potem wpis w `WIDOKI_GOSCIA` i `DO_PRZYZNANIA`.

Funkcje danych dla gości (pola prywatne nie trafiają do kontekstu szablonu):

| Funkcja | Zwraca | Szablony |
|---|---|---|
| `kalendarz.mock.get_shared_busy(start, end)` | `list[ZajetyBlok]`: `start, koniec: datetime, caly_dzien: bool, tytul: str` (tytuł tylko dla `Wydarzenie.udostepnione`, inaczej `""`; wydarzenia wstępne pominięte) | `kalendarz/gosc/{tydzien,miesiac}.html`, `gosc/partials/{siatka_tydzien,siatka_miesiac,blok,nawigacja}.html` |
| `kalendarz.mock.get_public_busy(start, end)` | `list[ZajetyBlok]` z `tytul=""` zawsze (niezalogowani: bez tytułów, nawet udostępnionych) | `kalendarz/gosc/sprawdz.html`, `gosc/partials/siatka_tydzien.html` |
| `biblioteka.mock.get_owned_titles(kategoria=None)` | `list[TytulGoscia]`: `typ, tytul, tworca: str, rok: int` (status ≠ „chce”) | `biblioteka/gosc/index.html`, `gosc/partials/tytuly.html` |
| `biblioteka.mock.get_guest_recommendations(kategoria, gatunek)` | `list[TytulGoscia]` (ocena tylko do wyboru, nie wychodzi) | `biblioteka/gosc/polecanie.html`, `gosc/partials/polecanie_wyniki.html` |
| `jedzenie.mock.get_shared_recipes(q="")` | `list[PrzepisGoscia]`: `id, nazwa, porcje, tagi` (tylko `Przepis.udostepniony`) | `jedzenie/gosc/przepisy.html`, `gosc/partials/przepisy_lista.html` |
| `jedzenie.mock.get_shared_recipe(id)` | `PrzepisGoscia \| None` + `skladniki: (SkladnikGoscia(nazwa, gramy), …)`, `kroki` — bez makro | `jedzenie/gosc/przepis.html` |
| `wiedza.mock.get_certificate_portfolio()` | `list[CertyfikatGoscia]`: `slug, nazwa, dostawca, egzamin, zdany: date\|None, wazny_do, link_odznaki` (tylko status „zdany”, bez wyniku) | `wiedza/gosc/portfolio.html` |
| `wiedza.mock.get_portfolio_certificate(slug)` | `CertyfikatGoscia \| None` | `wiedza/gosc/certyfikat.html` |

**Zaproszenie na wydarzenie** (`/kalendarz/zaproszenie/`, także anonim): `kalendarz.forms.ZaproszenieForm` — `kto`, `kontakt` (e-mail/telefon), `tytul`, `data` (nie w przeszłości), `godz_od`, `godz_do` (> od), `miejsce`, `wiadomosc`.
Dziś: sprawdza kolizję z `get_public_busy()` i zwraca komunikat zapisu („wolny” / „jestem zajęty”). TODO(backend): zapis jako propozycja do akceptacji (np. wydarzenie wstępne),
powiadomienie właściciela, **limit zgłoszeń / antyspam** (formularz jest publiczny), dane zapraszającego widoczne tylko dla właściciela.

Nowe flagi w danych właściciela: `Wydarzenie.udostepnione` (checkbox „Udostępnione gościom” we wspólnej części formularzy wydarzeń), `Przepis.udostepniony` (checkbox w `PrzepisForm`).
U właściciela ekrany z wersją gościa mają etykietę „Widoczne dla …” (`dostep.etykieta_widocznosci()`; dla modułów z `DO_PRZYZNANIA` — imiona osób z ważnym przyznaniem).

---

## prezenty

Cel: osoba, która nie wie, co kupić, szybko dostaje odpowiedź, a właściciel **nie widzi, co kto kupuje**.
Pliki: `web/prezenty/` (`mock.py`, `views.py`, `forms.py`, `tokeny.py`, `templatetags/prezenty_url.py` — tag `{% purl %}` buduje adres z tokenem albo bez),
szablony `templates/prezenty/` (właściciel) i `templates/prezenty/gosc/` (gość), `static/css/prezenty.css`.

**Zasada prywatności**: funkcje dla właściciela nigdy nie zwracają rezerwacji ani flagi „zarezerwowane”. Gość dostaje osobną dataclass `PomyslGoscia`.
Właściciel na ekranach gościa (także z tokenem) widzi listę bez stanu rezerwacji i bez „Kupuję to”.

| Funkcja (`prezenty/mock.py`) | Argumenty | Zwraca | Kto |
|---|---|---|---|
| `get_gift_ideas_owner(status=None)` | `status: "aktywna"\|"ukryta"\|"otrzymana"\|None` | `list[PomyslNaPrezent]`: `id, nazwa, kategoria, cena_od, cena_do: Decimal\|None, priorytet: 1\|2\|3, link, notatka, zrodlo: "wlasny"\|"elektronika"\|"biblioteka", zrodlo_id, ukryty, otrzymany` (+ `status`, `automatyczna`) — **bez rezerwacji** | właściciel |
| `get_gift_idea_owner(id)` | `id: int` | `PomyslNaPrezent \| None` | właściciel |
| `get_auto_sources()` | — | `list[PomyslNaPrezent]` ze źródeł automatycznych: Elektronika → Do kupienia z `moze_byc_prezentem` (id 1000+), Biblioteka ze statusem „chce” (id 2000+) | właściciel |
| `get_sources_settings()` | — | `UstawieniaZrodel(elektronika: bool, biblioteka: bool, kategorie_magazynu: list[str])` | właściciel |
| `get_guest_links()`, `get_guest_link(id)` | — / `id` | `list[LinkDlaGosci]` / `LinkDlaGosci\|None`: `id, etykieta, utworzono: date, waznosc_dni: int` (+ `wazny_do`) | właściciel, `tokeny.sprawdz_token` |
| `get_revoked_links()` | — | `set[int]` id unieważnionych linków | `tokeny.sprawdz_token` |
| `utworz_link(etykieta, waznosc_dni)` | | `LinkDlaGosci` (dziś bez zapisu — wygenerowany adres działa dopiero po zapisie w backendzie) | właściciel |
| `get_occasions()`, `get_next_occasion()` | — | `list[Okazja]` / `Okazja\|None`: `nazwa, data` (+ `za_dni`) — TODO: z kalendarza | wszyscy |
| `get_preferences()` | — | `Preferencje(rozmiary: dict[str,str], ulubione_kolory, ulubione_marki, czego_nie_kupowac: list[str])` | wszyscy |
| `get_gift_ideas_guest(z_rezerwacjami=True)` | | `list[PomyslGoscia]`: pola jak wyżej bez `zrodlo*`/`ukryty`/`otrzymany` + `zarezerwowany: bool\|None` (None u właściciela); tylko aktywne | gość |
| `get_gift_idea_guest(id, z_rezerwacjami=True)` | | `PomyslGoscia \| None` | gość |
| `zarezerwuj(pomysl_id, nick="")` | | `Rezerwacja(id, pomysl_id, nick, kiedy)` | gość (POST „Kupuję to”) |
| `cofnij_rezerwacje(rezerwacja_id)` | | `bool` | gość — tylko z tej samej przeglądarki |
| `zaproponuj(budzet, okazja="", pomin=())` | `budzet: Decimal\|None` | do 3 × `PomyslNaPrezent` (aktywne, `cena_od <= budzet`, wg priorytetu; widok pomija zarezerwowane). TODO: opcjonalnie agent przez Claude API, **wyłącznie na danych z prezenty** | gość („Nie wiem, co kupić”) |
| `get_owned_for_guests()` | — | `JuzMam(biblioteka: list[str], magazyn: list[str])` — tytuły z Biblioteki (status ≠ „chce”) i same nazwy z Magazynu z wybranych kategorii (bez lokalizacji i ilości) | gość („Tego już mam”) |
| `get_general_ideas()` | — | `list[PomyslOgolny(nazwa, opis, cena_od, cena_do)]` (karty podarunkowe, doświadczenia) | gość |

**Linki dla gości**: `/prezenty/g/<token>/…` (`g_index, g_pozycja, g_kupuje, g_cofnij, g_nie_wiem, g_mam, g_pomysly`).
Token = `TimestampSigner(salt="nf-prezenty").sign(str(link.id))`, sprawdzany z `max_age = waznosc_dni` i listą unieważnionych.
Zły / wygasły / zmieniony / unieważniony → `prezenty/gosc/link_niewazny.html`, **403**. Token daje rolę gościa tylko w widokach `prezenty` (żadnych ciasteczek roli).
Każda odpowiedź z tokenem ma `Referrer-Policy: no-referrer`; linki do sklepów `rel="noopener noreferrer" target="_blank"`.

**Rezerwacje w przeglądarce**: podpisane ciasteczko `nf_prezenty_rez` (salt `nf-prezenty-rezerwacje`, `"rez_id:pomysl_id,…"`, path `/prezenty/`, httponly, Lax, 1 rok).
Cofnięcie bez tego ciasteczka → 403 (POST). TODO(backend): trwały zapis rezerwacji; stan „zarezerwowane” dla innych gości z bazy.

| Adres | Metoda | Formularz / działanie | Dziś |
|---|---|---|---|
| `/prezenty/` | GET | właściciel: lista ze statusem (`?status=`); gość: lista z filtrami `?kategoria=&budzet=`, najbliższa okazja, „Rozmiary i preferencje” | dane z mock |
| `dodaj/`, `pozycja/<id>/edytuj/` | GET dialog / POST | `PomyslForm` | komunikat zapisu |
| `pozycja/<id>/status/` | GET dialog / POST | aktywna / ukryta / otrzymana (też „Ukryj” na Źródłach) | komunikat zapisu |
| `pozycja/<id>/otrzymalem/` | GET dialog / POST | przenieś do Magazynu lub Biblioteki + przypomnienie o podziękowaniu | komunikat zapisu + TODO |
| `zrodla/`, `preferencje/` | GET / POST | ustawienia źródeł, preferencje | komunikat zapisu |
| `linki/`, `linki/dodaj/`, `linki/<id>/uniewaznij/` | GET / POST | lista, generowanie (etykieta, ważność w dniach), unieważnienie | komunikat zapisu |
| `pozycja/<id>/kupuje/`, `rezerwacja/<id>/cofnij/` | GET dialog / POST | rezerwacja z opcjonalnym nickiem, cofnięcie | ciasteczko przeglądarki |
| `nie-wiem/`, `tego-juz-mam/`, `pomysly/` | GET | propozycje, „Tego już mam”, pomysły ogólne | dane z mock |

---

## kalendarz

Encje: WYDARZENIE (etag, sync_token), REGULA_POWTARZANIA. Wystąpienia serii mają `id = "<seria_id>-RRRRMMDD"`
i wspólne `seria_id` (backend może użyć własnego schematu id, byle `get_event(id)` je rozumiało).

**Wydarzenie** (`kalendarz.mock.Wydarzenie`): `id: str, tytul: str, rodzaj: "kilkugodzinne"|"okresowe"|"kilkudniowe"|"calodniowe",
start: datetime, koniec: datetime (wyłączny; całodniowe kończą się o 00:00 dnia następnego), kategoria_id: int, kalendarz_id: int,
miejsce: str, caly_dzien: bool, status: "potwierdzone"|"wstepne", seria_id: str|None, regula: RegulaPowtarzania|None,
przypomnienia_min: list[int], pliki: list[str], opis: str, etag: str`; właściwość `cykliczne` i metoda `dni() -> list[date]`.

**RegulaPowtarzania**: `czestotliwosc: "codziennie"|"co_tydzien"|"co_miesiac"|"co_rok", interwal: int, dni_tygodnia: list[int] (0=pn),
koniec_typ: "nigdy"|"data"|"liczba", koniec_data: date|None, liczba_wystapien: int|None`, metoda `opis() -> str`.

| Funkcja (`kalendarz/mock.py`) | Argumenty | Zwraca | Szablony |
| --- | --- | --- | --- |
| `get_week_events(start, end)` | `date, date` (włącznie) | `list[Wydarzenie]` nachodzące na zakres, z rozwiniętymi wystąpieniami serii, posortowane po `start` | `tydzien.html`, `partials/siatka_tydzien.html`, `wydarzenie_pozycja.html`, `wybierz.html`, `partials/wybierz_lista.html` |
| `get_month_events(rok, miesiac)` | `int, int` | jak wyżej dla miesiąca | `miesiac.html`, `partials/siatka_miesiac.html` |
| `get_event(id)` | `str` | `Wydarzenie \| None` (None → 404) | `partials/wydarzenie.html` |
| `get_events(ids)` | `list[str]` | `list[Wydarzenie]` w kolejności ids, nieznane pomijane | `akcja.html`, `partials/formularz_akcji.html`, `dialog_zakres.html`, `dialog_usun.html` |
| `search_events(tekst, od, do, kategoria_id, limit=50)` | `str, date\|None, date\|None, int\|None` | `list[Wydarzenie]` | `szukaj.html`, `partials/wyniki.html` |
| `find_free_slots(od, do, czas_min, godz_od, godz_do, limit=30, regula=None)` | `date, date, int, time, time, int, RegulaPowtarzania\|None` | `list[WolnyTermin]`: `start, koniec: datetime`, `minuty: int`; bez terminów z przeszłości; z regułą: pory wolne we wszystkich wystąpieniach serii zaczynającej się danego dnia | `wolne.html`, `partials/sloty.html` |
| `find_free_ranges(od, ile_dni, limit=5, naprzod=60)` | `date, int, int, int` | `list[(WolnyTermin, list[Konflikt])]` — najbliższe okresy pełnych dni z najmniejszą liczbą kolizji (pusta lista = całkiem wolne) | `krok_wynik.html`, `partials/sloty.html` |
| `check_conflicts(start, koniec, pomin_ids, regula=None)` | `datetime, datetime, list[str] (id albo seria_id), RegulaPowtarzania\|None` (z regułą: wystąpienia do roku naprzód, najwyżej 60) | `list[Konflikt]`: `wydarzenie: Wydarzenie, nakladanie_min: int` (pomija całodniowe i wstępne) | `partials/dialog_konflikt.html` |
| `propose_slot(start, koniec, pomin_ids, regula=None, do_dnia=None, godz_od=7:00, godz_do=22:00)` | jw. + `date\|None, time, time` | `WolnyTermin \| None` z `sposob: "zadany"\|"po_ostatnim"\|"inna_godzina"\|"inny_dzien"` i `regula` (po zmianie dnia). Kolejność: żądany termin → ten sam dzień 45 min po ostatnim wydarzeniu → inna luka tego dnia (45 min odstępu) → kolejne dni (do 30; co tydzień: do 6) | `partials/formularz_wydarzenia.html`, `partials/sloty.html`, `partials/sposob_terminu.html` |
| `find_duplicates(tytul, start)` | `str, datetime` | `list[Wydarzenie]` (ten sam tytuł i start) | walidacja w `forms.py` |
| `parse_quick_text(tekst, szablon_id)` | `str, int\|None` | `WynikSzybkiegoDodania`: `tytul, rodzaj, start, koniec, miejsce, rozpoznane: list[str]` (tu reguły regex; docelowo np. Claude API w backendzie) | `partials/szybkie_wynik.html` |
| `get_templates()` / `get_template(id)` | — / `int` | `list[SzablonWydarzenia]`: `id, nazwa, tytul, czas_trwania_min, kategoria_id, rodzaj` | `szybkie.html`, `forms.SzybkieForm` |
| `get_calendars()` | — | `list[Kalendarz]`: `id, nazwa, kolor, sync_token` | formularze, `partials/wydarzenie.html` |
| `get_categories()` | — | `wspolne.get_categories("kalendarz")` | siatki, formularze |
| `get_home_location()` | — | `str` — domyślne miejsce z HomeBase | `forms.KilkugodzinneForm`, `parse_quick_text` |

Rozwinięcie reguły: `RegulaPowtarzania.wystapienia(od, ile, do=None)` (jak RRULE: brakujące dni miesiąca są pomijane) — w backendzie zastąpić RRULE.
Skróty z formularza (`dni_robocze`, `co_2_tygodnie`, `co_kwartal`, `co_pol_roku`) `form.regula()` zamienia na zwykłą regułę, więc backend dostaje tylko cztery częstotliwości powyżej.

### POST (wszystkie przez `_zapis_z_kontrola_konfliktu` → `zapis_stub`)

Przepływ: formularz → walidacja (czas, strefa, duplikaty) → `check_conflicts` (pomijane, gdy czas bez zmian)
→ konflikt: odpowiedź z `HX-Retarget: #nf-dialog-body` (okno: przesuń / zapisz mimo to / wstępne; pole `decyzja_konfliktu`)
→ zapis z kontrolą **etag** i kolejką → po zapisie: przypomnienia, log, bufor „cofnij” (`partials/po_zapisie.html`).

| URL | Formularz | Pola `cleaned_data` | Backend |
| --- | --- | --- | --- |
| `dodaj/kilkugodzinne/` | `KilkugodzinneForm` | `tytul, data, godz_od, godz_do, strefa, miejsce` + wspólne: `kategoria: int, kalendarz: int, przypomnienia: list[str min], pliki: list[UploadedFile], opis, status, edytowane_id` | `save_event(...)`; termin z `form.termin()` |
| `dodaj/okresowe/` | `OkresoweForm` | jw. + `czestotliwosc, interwal, dni_tygodnia: list[int], koniec_typ, koniec_data, liczba_wystapien`; `form.regula()` | zapis serii |
| `dodaj/kilkudniowe/` | `KilkudnioweForm` | `tytul, start, koniec (naive, w strefie `strefa`), strefa, miejsce` + wspólne | |
| `dodaj/calodniowe/` | `CalodnioweForm` | `tytul, data_od, data_do, miejsce` + wspólne | |
| `dodaj/szybkie/` | `SzybkieForm` | `tekst, szablon` → nic nie zapisuje, zwraca wypełniony formularz rodzaju | `parse_quick_text` |
| `akcja/edytuj/?ids=…&zakres=` | jeden: formularz rodzaju z `initial_z_wydarzenia`; kilka: `EdycjaWieluForm` (`kategoria, kalendarz, miejsce, status, przypomnienia, zastap_przypomnienia`; puste = bez zmian) | `update_events(ids, zakres, zmiany, etag)` |
| `akcja/przesun/?ids=…&zakres=` | `PrzesunForm` | `tryb: "plus"\|"data", przesuniecie_h: int, nowy_start: datetime`; `form.nowy_termin(e)` | `move_events(...)` |
| `akcja/usun/?ids=…&zakres=` | `UsunForm` | `potwierdzenie: bool` | `delete_events(ids, zakres)` + bufor cofania |

`zakres` ∈ `to` / `nastepne` / `wszystkie` (wymagany, gdy któreś wydarzenie jest cykliczne).

Prosta ścieżka: `dodaj/?typ=jednodniowe|dluzsze` (lista rozwijana i pola) → `dodaj/krok/<typ>/?sprawdz=1` (wynik). Zapis idzie zwykłym POST na
`dodaj/kilkugodzinne|okresowe|calodniowe/` z polami z `forms.dane_do_zapisu`, więc backend nie potrzebuje osobnego endpointu.

Fragmenty GET: `?od=` (siatka tygodnia), `miesiac/?m=`, `wydarzenie/<id>/` (okno), `wybierz/?akcja=&od=`, `szukaj/?…` (`#wyniki`),
`wolne-terminy/?…` (`#sloty`), `regula/podglad/?…` (podgląd reguły).

---

## planowanie

Plik: `web/planowanie/mock.py`. Kwoty Decimal (PLN brutto/mies.), daty `date`/`datetime` (Europe/Warsaw).

### Funkcje danych
| Funkcja | Argumenty | Zwraca | Szablony |
|---|---|---|---|
| `get_goals(poziom=None)` | `poziom`: "rok"\|"kwartal"\|"miesiac"\|None | `list[Cel(id:int, poziom:str, tytul:str, okres:str, postep:int 0–100, rodzic_id:int\|None, miernik:str)]` | index, cele, tydzien; CelForm (lista celów nadrzędnych) |
| `get_tasks(priorytet=None)` | `priorytet`: "dzis"\|"tydzien"\|"kiedys"\|None | `list[Zadanie(id, tytul, termin:date\|None, czas_min:int\|None, projekt:str, priorytet:str, zrobione:bool, blok_w_kalendarzu:bool)]` | index, dzis, kiedys, zadania, partials/zadania_lista, partials/zadanie |
| `get_week_plan(pn)` | `pn: date` (poniedziałek) | `list[(date, list[Zadanie])]`, 7 dni | tydzien, partials/plan_tygodnia |
| `get_inbox()` | — | `list[PozycjaInbox(id, tekst, dodano:datetime, zrodlo:str)]` | index, inbox, partials/inbox_lista |
| `get_inbox_item(id)` | `id:int` | `PozycjaInbox\|None` (None → 404) | partials/dialog_priorytet |
| `get_week_review(pn)` | `pn: date` | `PrzegladTygodnia(od:date, do:date, zrobione:list[Zadanie], niezrobione:list[Zadanie], notatka:str)` | przeglad |
| `get_career_goal()` | — | `CelZawodowy(stanowisko, branza, widelki_od:Decimal, widelki_do:Decimal, tryb:str, termin:date\|None)` | kariera, cel_zawodowy, oferta |
| `get_career_documents()` | — | `list[DokumentKariery(id, nazwa, typ:str ("CV PL"/"CV EN"/"portfolio"/…), link:str, aktualizacja:date)]` | kariera, dokumenty; DopasowanieCVForm (typ zaczynający się od "CV") |
| `get_offers(zrodlo=None, status=None)` | `zrodlo`: klucz ZRODLA_OFERT; `status`: "nowa"\|"odrzucona"\|"aplikowano" | `list[Oferta(id, stanowisko, firma, zrodlo, link, widelki_od:Decimal\|None, widelki_do:Decimal\|None, lokalizacja, umowa, wymagania:list[Wymaganie(umiejetnosc, mam:bool, poziom:int)], dodano:date, status, powod_odrzucenia)]` | kariera, oferty, partials/oferty_lista |
| `get_offer(id)` | `id:int` | `Oferta\|None` | oferta, aplikuj |
| `evaluate_offer(oferta)` | `Oferta` | `dict{pokrycie:int %, braki:list[str], widelki_ok:bool, rekomendacja:"aplikuj"\|"rozważ"}` | oferty, oferta, aplikuj |
| `get_recruitments(status=None)` | `status`: klucz STATUSY_REKRUTACJI | `list[Rekrutacja(id, oferta_id, stanowisko, firma, wyslano:date, status, kontakt:wspolne.Kontakt\|None, wersja_cv:str, etapy:list[Etap(nazwa, data:datetime, wynik:str, notatka:str)], followup:date\|None, notatka_odmowy:str, oferta_kwota:Decimal\|None)]` | index, kariera, rekrutacje |
| `get_recruitment(id)` | `id:int` | `Rekrutacja\|None` | rekrutacja |

Stałe: `POZIOMY_CELOW`, `PRIORYTETY` (dzis/tydzien/kiedys/usun), `ZRODLA_OFERT` (skrypt/polecenie/networking/wydarzenie/staz/freelance), `STATUSY_REKRUTACJI`.
Rekruter → wspolne KONTAKT; w szablonach tylko `osoba_skrot`.

### POST (wszystkie dziś → `zapis_stub`, „Zapis niezaimplementowany (backend)”)
| URL | Formularz | Pola |
|---|---|---|
| `/planowanie/formularz/cel/` | CelForm | poziom, tytul, okres, rodzic (wymagany dla kwartal/miesiac), miernik |
| `/planowanie/formularz/zadanie/` | ZadanieForm | tytul, termin, czas_min, projekt, priorytet, blok_w_kalendarzu (wymaga terminu i czasu → KALENDARZ) |
| `/planowanie/formularz/inbox/` | InboxForm | tekst |
| `/planowanie/inbox/<id>/priorytet/` | PriorytetForm | id, priorytet (dzis/tydzien/kiedys/usun), termin |
| `/planowanie/zadania/<id>/zrobione/` | — | (odhaczenie zadania; zwraca fragment `<li>`) |
| `/planowanie/przeglad/` | PrzegladForm | przenies (multi id niezrobionych), notatka, korekta_planu |
| `/planowanie/kariera/cel/` | CelZawodowyForm | stanowisko, branza, widelki_od, widelki_do, tryb, termin, cel_na_rok |
| `/planowanie/formularz/oferta/` | OfertaForm | stanowisko, firma, zrodlo, link, lokalizacja, umowa, widelki_od, widelki_do, wymagania (po przecinku) |
| `/planowanie/formularz/odrzuc/` | OdrzucForm | oferta_id, powod |
| `/planowanie/kariera/oferty/<id>/aplikuj/` | DopasowanieCVForm (multipart) | wersja_cv, zmiany, list_motywacyjny (PDF), data_wyslania (≤ dziś), link, kontakt |
| `/planowanie/formularz/followup/` | FollowupForm | rekrutacja_id, data (≥ dziś), tresc |
| `/planowanie/formularz/etap/` | EtapForm | rekrutacja_id, nazwa, data (datetime), notatka, do_kalendarza |
| `/planowanie/formularz/odmowa/` | OdmowaForm | rekrutacja_id, czego_zabraklo, do_wiedzy (→ WIEDZA) |
| `/planowanie/formularz/negocjacje/` | NegocjacjeForm | rekrutacja_id, wynagrodzenie, umowa, data_startu (> dziś), notatki |
| `/planowanie/formularz/decyzja/` | DecyzjaForm | rekrutacja_id, decyzja (przyjmuje/odrzucam), uzasadnienie |

---

## rzeczy_okresowe

Encje: ZADANIE_OKRESOWE, WYKONANIE, NAWYK, LEK (pole `nazwa` szyfrowane; listy i powiadomienia tylko `etykieta`).

### Funkcje `web/rzeczy_okresowe/mock.py`
| Funkcja | Zwraca | Szablony |
|---|---|---|
| `get_today_and_overdue(dzien=None)` | `list[ZadanieOkresowe]` (id:int, nazwa:str, kategoria:str, rodzaj:str ∈ staly/odstep/licznik/waznosc/sezon/zapas, regula:str, nastepny_termin:date, przypomnienie_dni:int, eskalacja:str, koszt_roczny:Decimal, powiazanie:str, ostatnie_wykonanie:date\|None, wrazliwe:bool; property dni_do_terminu:int, zalegle:bool) | index.html, partials/zadanie_pozycja.html |
| `get_upcoming(dni=30)` | `list[ZadanieOkresowe]` | index.html |
| `get_task(id)` | `ZadanieOkresowe \| None` | partials/zadanie.html, partials/akcja_form.html |
| `get_task_history(zadanie_id)` | `list[Wykonanie]` (id, zadanie_id, data:date, wynik:str ∈ WYNIKI, notatka:str) | partials/zadanie.html |
| `compute_next_due(zadanie_id, wykonano:date)` | `date` — następny termin wg rodzaju | uwaga po zapisie akcji |
| `get_stock_items()` | `list[(id, nazwa)]` z magazynu | ZapasForm (choices) |
| `get_people()` | `list[(id, "Imię N.")]` | ZadanieBazaForm.osoba |
| `get_medications()` | `list[Lek]` (id, etykieta:str, nazwa:str zaszyfrowana, godziny:list[time], zapas_szt:int, dawka_szt:int, recepta_do:date\|None; property dzienne_zuzycie, zapas_dni, malo) | leki.html |
| `get_medication(id)` | `Lek \| None` | lek.html, partials/dawka_form.html |
| `get_dose_schedule(dzien=None)` | `list[Dawka]` (lek_id, etykieta, godzina:time, status ∈ przyjeta/oczekuje/pozniej/pominieta) | index.html, leki.html, partials/dawka_pozycja.html |
| `get_medication_history(lek_id, dni=7)` | `list[(date, przyjete:int, plan:int)]` | lek.html |
| `get_trip_templates()` / `get_trip_template(id)` | `SzablonWyjazdu` (id, nazwa, rodzaj, zadania:list[ZadanieWzgledne(dni:int, tresc:str)], checklista:list[str]) | szablony.html, szablon.html, partials/plan_szablonu.html |
| `get_habits()` | `list[Nawyk]` (id, nazwa, cel_tygodniowy:int, wykonane_w_tygodniu:int, seria_tygodni:int, dni:list[bool]×7) | nawyki.html |
| `get_annual_costs(rok)` | `list[PozycjaKosztu]` (zadanie:str, kategoria:str, kwota:Decimal) | koszty.html, partials/koszty_tabela.html |

Stałe: `KATEGORIE` (slug→nazwa), `RODZAJE` (slug→(nazwa, opis)), `WYNIKI`.

### POST
| URL | Formularz | Pola |
|---|---|---|
| `/rzeczy-okresowe/zadanie/<id>/akcja/` | AkcjaForm | akcja (zrobione/przeloz/pomin), nowa_data (wymagana przy przeloz, > dziś), notatka → zrobione/pomin: WYKONANIE + przeliczenie terminu |
| `/rzeczy-okresowe/dodaj/<kategoria>/<rodzaj>/` | StalyForm / OdstepForm / LicznikForm / WaznoscForm / SezonForm / ZapasForm | wspólne: nazwa, dni_wczesniej, eskalacja, przedmiot, osoba, koszt, do_kalendarza; reguła: staly(dzien_miesiaca, co_ile_miesiecy), odstep(odstep_dni, ostatnie_wykonanie), licznik(co_ile, jednostka, stan_obecny), waznosc(data_wygasniecia), sezon(okno_od, okno_do, warunek_pogody), zapas(przedmiot_magazyn, zuzycie_dzienne, prog_dni) |
| `/rzeczy-okresowe/leki/<id>/dawka/` | DawkaForm | decyzja (przyjete/pozniej), godzina, za_ile_min → przyjęte: zapas −dawka, mało → zakupy/recepta; później: ponowne powiadomienie (bez nazwy leku) |
| `/rzeczy-okresowe/nawyki/dodaj/` | NawykForm | nazwa, cel_tygodniowy (1–7) |

GET z parametrami: `/szablony/<id>/?data=` (SzablonDataForm), `/koszty/?rok=` (KosztyForm).

---

## magazyn

Encje (dataclassy w `web/magazyn/mock.py`): PRZEDMIOT `Przedmiot(id, nazwa, kategoria, lokalizacja_id, jednostka, minimum: Decimal, ean, kod_qr, tagi: list[str], zdjecia: list[str], ma_dokumenty: bool, partie: list[Partia])` + właściwości `ilosc`, `ponizej_minimum`, `najblizsza_waznosc`, `lokalizacja` (ścieżka str); PARTIA `Partia(id, przedmiot_id, ilosc: Decimal, data_waznosci: date|None, cena: Decimal|None, data_zakupu: date)`; RUCH `Ruch(id, przedmiot_id, typ, ilosc, data, notatka, kontakt_id, kwota, do_statystyk: bool)`; WYPOZYCZENIE `Wypozyczenie(id, kierunek "ode_mnie"|"od_kogos", nazwa, kontakt_id, data_wydania, termin_zwrotu, przedmiot_id|None, przypominaj_co_dni, stan_przy_wydaniu, data_zwrotu|None, stan_przy_zwrocie)` + `po_terminie`, `kontakt` (wspolne.Kontakt); GWARANCJA `Gwarancja(id, przedmiot_id, nazwa, koniec_producenta, koniec_sklepu, nr_seryjny, dokumenty: list[str], przypomnienie_dni)` + `koniec_ochrony`, `status` (aktywna|konczy_sie|wygasla); REKLAMACJA `Reklamacja(id, gwarancja_id, opis, gdzie, data, nr_zgloszenia, status, notatka)`; pomocnicze: `Szkic(id, zrodlo, nazwa, ilosc, cena, ean, pewnosc: int, opis_zrodla)`, `PozycjaListy(id, nazwa, ilosc, przedmiot_id|None, odhaczona)`.
Słowniki: POWODY_USUNIECIA, TYPY_RUCHU, STATUSY_REKLAMACJI, ZRODLA_SZKICOW, STATUSY_GWARANCJI.

| Funkcja | Argumenty | Zwraca | Szablony |
|---|---|---|---|
| get_items | kategoria=None, tag=None, lokalizacja_id=None | list[Przedmiot] | index (liczba), szukaj (filtr), usun_wybor, formularze (choices) |
| get_item | id | Przedmiot\|None | karta, partia, usun, dodaj_do_listy, przenies; elektronika/karta |
| search_items | q, limit=10 | list[Przedmiot] (literówki OK) | czy_jest, usun_wybor, szukaj |
| suggest_names | q, limit=6 | list[str] | partials/podpowiedzi, szukaj_wyniki (0 wyników) |
| find_by_code | kod (EAN / QR przedmiotu / QR półki) | list[Przedmiot] | szukaj (skan), usun_wybor, zwrot_wybor, WypozyczenieForm |
| get_movements | przedmiot_id | list[Ruch] (najnowsze pierwsze) | partials/karta_tresc |
| get_past_history | q | list[(nazwa, Ruch)] — rzeczy, których już nie ma | szukaj_wyniki („Było kiedyś?”) |
| get_low_stock | — | list[Przedmiot] poniżej minimum | index |
| get_expiring | dni | list[(Przedmiot, Partia)] | index |
| get_categories / get_tags | — | list[str] | szukaj, NowyPrzedmiotForm |
| get_locations | — | list[wspolne.Lokalizacja] (+kod_qr) | formularze lokalizacji, szukaj |
| get_drafts / get_draft | zrodlo / id | list[Szkic] / Szkic | szkice, partials/szkice_lista |
| get_shopping_list | — | list[PozycjaListy] | lista_zakupow |
| get_loans | aktywne=True | list[Wypozyczenie] (po terminie na górze) | index, wypozyczenia, zwrot_wybor |
| get_loan | id | Wypozyczenie\|None | zwrot, partials/przedluz |
| is_item_available | przedmiot_id | bool | WypozyczenieForm |
| get_item_loan | przedmiot_id | Wypozyczenie\|None | karta_tresc |
| get_warranties | archiwum=False | list[Gwarancja] (po końcu ochrony) | index, gwarancje, archiwum, reklamacje, ReklamacjaForm |
| get_warranty / get_item_warranty | id / przedmiot_id | Gwarancja\|None | karta_tresc; elektronika/karta |
| get_claims / get_claim | — / id | list[Reklamacja] / Reklamacja | gwarancje, reklamacje, archiwum, partials/reklamacja_status |

### POST-y (wszystkie dziś → „Zapis niezaimplementowany (backend)”)
- `/magazyn/dodaj/szkice/link/` LinkForm: url → parser linku tworzy Szkic(e)
- `/magazyn/dodaj/szkice/paragon/` ParagonForm (multipart): zdjecie → OCR tworzy Szkic(e)
- `/magazyn/dodaj/nowy/` NowyPrzedmiotForm (multipart): nazwa, kategoria, zdjecie, minimum, ean, ilosc, data_waznosci, cena, lokalizacja(int; z kod_polki), kod_polki, gwarancja("tak"/"nie"), paragon, nr_seryjny, koniec_producenta, koniec_sklepu → PRZEDMIOT + PARTIA + RUCH(dodanie) [+ GWARANCJA, DOKUMENT; cena → FINANSE]
- `/magazyn/dodaj/partia/<id>/` PartiaForm (multipart): jak wyżej bez pól przedmiotu → PARTIA + RUCH
- `/magazyn/lista-zakupow/dodaj/<id>/` (bez pól) → dopisanie do listy zakupów
- `/magazyn/usun/<id>/` UsunForm: partia(int), calosc("calosc"|"czesc"), ilosc, powod(zuzycie|wyrzucenie|sprzedaz|wypozyczenie|korekta), dlaczego, komu(kontakt_id), kwota, notatka → RUCH (korekta: do_statystyk=False); powod=wypozyczenie nie zapisuje, przekierowuje do wypożyczeń
- `/magazyn/wypozyczenia/nowe/?kierunek=ode_mnie|od_kogos` WypozyczenieForm (multipart): przedmiot(int; z kod), kod | nazwa, zdjecie, do_magazynu; kontakt(int), termin_zwrotu, przypominaj_co_dni, zdjecie_stanu, stan → WYPOZYCZENIE + termin w KALENDARZ + PRZYPOMNIENIE
- `/magazyn/wypozyczenia/<id>/zwrot/` ZwrotForm (multipart): zdjecie, uwagi, stan_ok → zamknięcie, anulowanie przypomnień
- `/magazyn/wypozyczenia/<id>/przedluz/` PrzedluzForm: nowa_data → nowy termin, przeliczenie przypomnień
- `/magazyn/przedmiot/<id>/przenies/[?tryb=popraw]` PrzeniesForm: lokalizacja(int; z kod_polki), kod_polki, notatka → zmiana lokalizacji
- `/magazyn/gwarancje/dodaj/` GwarancjaForm (multipart): przedmiot(int), dokument, nr_seryjny, koniec_producenta, koniec_sklepu, przypomnienie_dni → GWARANCJA + DOKUMENT + PRZYPOMNIENIE
- `/magazyn/gwarancje/reklamacja/` ReklamacjaForm: gwarancja(int), opis, gdzie, data, nr_zgloszenia → REKLAMACJA(status=zgloszone)
- `/magazyn/gwarancje/reklamacje/<id>/status/` StatusReklamacjiForm: status, notatka, nowy_koniec_gwarancji, przypomnij_po_dniach → REKLAMACJA.status (+ GWARANCJA terminy)

---

## jedzenie

Mock: `web/jedzenie/mock.py`. Encje: PRZEPIS, WERSJA_PRZEPISU, SKLADNIK_PRZEPISU, PRODUKT (makro na 100 g; `przedmiot_id` → PRZEDMIOT w MAGAZYNIE). Makro jako `Makro(kcal, bialko, tluszcz, wegle: Decimal)`.

| Funkcja | Argumenty | Zwraca | Szablony |
|---|---|---|---|
| `get_products(q="")` | str | `[Produkt(id, nazwa, na_100g: Makro, przedmiot_id: int|None)]` | produkty.html, partials/produkty_lista.html; wybór w formularzach |
| `get_product(id)` | int | `Produkt|None` | — |
| `get_recipes(q="")` | str (nazwa lub tag) | `[Przepis(id, nazwa, porcje:int, skladniki:[SkladnikPrzepisu(id, produkt_id, gramy:Decimal)], kroki:[str], zrodlo_makro:"skladniki"|"reczne", makro_reczne_calosc: Makro|None, tagi:[str])]` | przepisy.html, partials/przepisy_lista.html, index.html |
| `get_recipe(id)` | int | `Przepis|None` | przepis.html, makro.html |
| `get_recipe_versions(przepis_id)` | int | `[WersjaPrzepisu(id, przepis_id, nazwa, utworzono:date, makro_porcja:Makro, skrot_sha256:str)]` | przepis.html |
| `macro_for(produkt, gramy)` | Produkt, Decimal | `Makro` | — |
| `compute_macro(przepis)` | Przepis | `(pozycje:[PozycjaSkladnika(skladnik, produkt, gramy, makro, gramy_przed)], calosc: Makro, porcja: Makro)` | przepis.html, przepisy_lista.html |
| `recalc(przepis, cel_porcja, tryb="calosc", wybrane_ids=None)` | Przepis, Makro, "calosc"|"wybrane", [id SKLADNIK_PRZEPISU] | `Przeliczenie(tryb, pozycje, makro_porcja, makro_calosc, cel_porcja, dokladnie:bool, roznice:[RoznicaMakra(makro, cel, wynik, roznica, roznica_proc)], wspolczynnik:Decimal|None, uwaga:str)`. Cel 0 = brak celu; `dokladnie` gdy każde |różnica| ≤ `TOLERANCJA_PROC` (3%). Ręczne makro → tylko skalowanie | partials/podglad.html |
| `get_meal_plan(od)` | date (poniedziałek) | `[PosilekPlanu(dzien, pora, przepis_id|None, nazwa, porcje)]` | plan.html, partials/plan_tydzien.html, index.html |
| `get_pantry()` | — | `[PartiaSpizarni(id, nazwa, ilosc:str, lokalizacja, termin:date|None, przedmiot_id; @dni_do_terminu)]` (partie z MAGAZYNU) | spizarnia.html, partials/spizarnia_lista.html |
| `get_expiring(dni=3)` | int | `[PartiaSpizarni]` po terminie lub kończące się | partials/zuzyj_alert.html (index, plan, spiżarnia) |
| `get_shopping_list()` | — | `[PozycjaZakupow(id, nazwa, ilosc:str, zrodlo, przedmiot_id, odhaczona)]` — ta sama lista co `magazyn.mock.get_shopping_list()` (do ujednolicenia w backendzie) | zakupy.html, index.html |

GET z podglądem na żywo: `/jedzenie/przepisy/<id>/makro/podglad/?kcal&bialko&tluszcz&wegle&tryb&wybrane*` → `partials/podglad.html` (hx-trigger `input delay:300ms from:#form-makro`).

POST (wszystkie przez `zapis_stub`):

| URL | Formularz | Pola / walidacja |
|---|---|---|
| `/jedzenie/przepisy/dodaj/` | `PrzepisForm` + formset `skl` (`SkladnikForm`) | nazwa, porcje 1–50, kroki (linie), zrodlo_makro; skl-N-produkt + skl-N-gramy (para wymagana razem, ≥1 składnik); przy „reczne” kcal/bialko/tluszcz/wegle wymagane (na całość) |
| `/jedzenie/przepisy/<id>/makro/` | `ZapisWersjiForm` | kcal, bialko, tluszcz, wegle (na porcję, ≥0, ≥1 niezerowe), tryb, wybrane (wymagane przy „wybrane”), nazwa_wersji (wymagana). Tworzy WERSJA_PRZEPISU, oryginał bez zmian; synchronizacja z agentem przepisów (SHA-256) |
| `/jedzenie/plan/dodaj/` | `PosilekForm` | dzien, pora, przepis albo nazwa, porcje |
| `/jedzenie/zakupy/dodaj/` | `PozycjaZakupowForm` | nazwa, ilosc |
| `/jedzenie/zakupy/<id>/odhacz/` | `OdhaczForm` | pozycja_id, kupione → nowa partia w MAGAZYNIE, wydatek w FINANSACH |

---

## trening

Dane: `web/trening/mock.py`. Kwoty nie występują; liczby z przecinkiem jako `Decimal`.

### Funkcje (do zastąpienia)
| Funkcja | Argumenty | Zwraca | Szablony |
|---|---|---|---|
| `get_goal()` | — | `Cel(typ:"sila"\|"kondycja"\|"sylwetka", opis:str, termin:date, treningi_w_tygodniu:int, kcal:int, bialko_g:int, tluszcz_g:int, wegle_g:int)` (makro → JEDZENIE) | trening/index.html, trening/cel.html |
| `get_week_plan()` | — | `list[DzienPlanu(dzien:int 0=pon, typ:"sila"\|"cardio"\|"mobilnosc"\|"wolne", nazwa:str, cwiczenia:list[Cwiczenie], godzina:str "HH:MM")]`, 7 pozycji; property `nazwa_dnia` | index.html, plan.html, partials/plan_lista.html |
| `get_logs(typ=None, limit=20)` | `typ:str\|None, limit:int` | `list[TreningLog(id:int, data:date, typ:str, czas_min:int, cwiczenia:list[Cwiczenie], samopoczucie:int 1–5, notatka:str)]`, najnowsze pierwsze | index.html, log.html, partials/log_lista.html |
| `get_log(id)` | `id:int` | `TreningLog \| None` (None → 404) | partials/log_wpis.html |
| `get_measurements()` | — | `list[Pomiar(data:date, waga_kg:Decimal, obwod_pasa_cm:Decimal, tetno_spoczynkowe:int, przysiad_1rm_kg:Decimal, bieg_5km_min:Decimal)]`, od najstarszego | pomiary.html |
| `get_progress()` | — | `list[Postep(nazwa:str, start:Decimal, teraz:Decimal, cel:Decimal, jednostka:str, wiecej_lepiej:bool)]`; properties `procent:int`, `ok:bool` (≥ 40%) | pomiary.html, postep.html, partials/postep_slupki.html |
| `assess_progress()` | — | `(ok:bool, slabe:list[str])` | index.html, postep.html, zmien_plan.html |
| `get_recovery(dni=7)` | `dni:int` | `list[Regeneracja(data:date, sen_h:Decimal, jakosc_snu:int 1–5, dzien_wolny:bool, zakwasy:int 0–3)]` | regeneracja.html |

`Cwiczenie`: nazwa:str, serie:int, powtorzenia:int\|None, ciezar_kg:Decimal\|None, czas_min:int\|None.

### POST (wszystkie przez `zapis_stub`)
| URL | formularz | pola |
|---|---|---|
| `/trening/cel/` | CelForm | typ, opis, termin (w przyszłości), treningi_w_tygodniu, kcal, bialko_g, tluszcz_g, wegle_g (makro ±10% od kcal) |
| `/trening/regeneracja/` | RegeneracjaForm | data, sen_h, jakosc_snu, dzien_wolny, zakwasy |
| `/trening/plan/zmien/` | ZmianaPlanuForm | dzien (0–6), typ, nazwa (wymagana poza „wolne”), godzina, powod, do_kalendarza (→ KALENDARZ) |
| `/trening/log/dodaj/` | LogForm | data (nie w przyszłości), typ, czas_min, cwiczenia (tekst „nazwa; 5x5; 80” w liniach; `cleaned_data` = lista sparsowanych linii), samopoczucie, notatka |
| `/trening/pomiary/` | PomiarForm | data, waga_kg, obwod_pasa_cm, tetno_spoczynkowe, przysiad_1rm_kg, bieg_5km_min |

GET HTMX: `/trening/plan/?typ=` i `/trening/log/?typ=` (filtr rodzaju), `/trening/log/<id>/` (okno).

---

## finanse

Plik: `web/finanse/mock.py`. Encje: TRANSAKCJA (kwota, kategoria, źródło), BUDZET. Kwoty Decimal (PLN, dodatnie; kierunek z `typ`).
Miesiąc jako `"RRRR-MM"` (`?m=`), błędny → bieżący (`miesiac_klucz`).

### Funkcje danych
| Funkcja | Argumenty | Zwraca | Szablony |
|---|---|---|---|
| `get_transactions(m=None, typ=None, kategoria=None, zrodlo=None)` | m:"RRRR-MM", typ: klucz TYPY, kategoria:str, zrodlo: klucz ZRODLA | `list[Transakcja(id, data:date, kwota:Decimal, typ:"przychod"\|"staly"\|"zmienny"\|"oszczednosc", kategoria:str, zrodlo:str, opis:str)]` malejąco po dacie | index, transakcje, partials/transakcje_lista |
| `get_income(m)` | m | `list[Transakcja]` (typ=przychod; wynagrodzenie ← PRACA, najem ← NIERUCHOMOŚĆ) | przychody, partials/przychody |
| `get_budget(m)` | m | `list[Budzet(miesiac, kategoria, plan:Decimal, wykonanie:Decimal; property procent, przekroczony, zostalo)]` | budzet, partials/budzet, partials/slupki_budzetu; BudzetForm |
| `get_fixed_expenses(m)` | m | `list[Transakcja]` (typ=staly; część ← RZECZY OKRESOWE) | stale |
| `get_subscriptions()` | — | `list[Subskrypcja(id, nazwa, kwota, okres:"mies."\|"rok", nastepna:date, kategoria; property miesiecznie)]` | stale, subskrypcje |
| `get_vps_cost(m)` | m | `KosztVPS(miesiac, zuzycie, prognoza, budzet: Decimal, pozycje: list[(usługa, Decimal)]; property alert:bool, procent:int)` | index (alert), stale, vps |
| `get_vps_history(m)` | m | `list[(“RRRR-MM”, Decimal)]` ostatnie 6 mies. | vps |
| `get_variable_expenses(m)` | m | `list[Transakcja]` (typ=zmienny) | zmienne, partials/zmienne_lista |
| `get_store_purchases(m)` | m | `list[Transakcja]` (zrodlo=magazyn ← MAGAZYN) | zmienne |
| `get_savings_goals()` | — | `list[CelOszczednosciowy(id, nazwa, cel, zebrane, termin:date\|None, miesiecznie; property procent)]` | index, oszczednosci |
| `get_month_summary(m)` | m | `dict{miesiac, przychody, stale, zmienne, wydatki, oszczednosci, saldo, plan, wykonanie: Decimal, budzet: list[Budzet]}` | index, miesiac, partials/miesiac |
| `get_year_summary(rok)` | rok:int | `dict{rok, miesiace: list[{nazwa, klucz, przychody, wydatki, saldo}], przychody, wydatki, saldo, max_miesiac, okresowe: list[(nazwa, Decimal)] ← RZECZY OKRESOWE, okresowe_suma, kategorie: list[(nazwa, Decimal)], max_kategoria}` | rok |
| `get_categories()` | — | `list[str]` (← wspolne.get_categories("finanse")) | TransakcjaForm, SubskrypcjaForm, zmienne (filtr) |

Pomocnicze (zostają w UI): `miesiac_klucz`, `miesiac_nazwa`, `miesiac_przesun`. Stałe: `TYPY`, `ZRODLA`, `MIESIACE`.

### POST
| URL | Formularz | Pola |
|---|---|---|
| `/finanse/transakcje/dodaj/` i `/finanse/formularz/transakcja/` | TransakcjaForm (multipart) | typ, kwota (> 0), data, kategoria, zrodlo, opis, paragon (PDF/JPG/PNG) |
| `/finanse/budzet/` | BudzetForm | miesiac (RRRR-MM), plan_<Kategoria> × 7 (Decimal ≥ 0) |
| `/finanse/formularz/subskrypcja/` | SubskrypcjaForm | nazwa, kwota, okres, nastepna, kategoria |
| `/finanse/formularz/vps/` | BudzetVPSForm | budzet, prog_procent (50–150) |
| `/finanse/formularz/cel/` | CelOszczednosciowyForm | nazwa, cel, zebrane (≤ cel), miesiecznie, termin (> dziś) |

---

## praca

Plik: `web/praca/mock.py`. Encje: APLIKACJA, WERSJA_CV, ETAP; rekruter → wspolne KONTAKT. Kwoty Decimal.
**Wyliczenia wynagrodzeń są uproszczone** (stałe współczynniki, bez progów, ulg, PPK) — do zastąpienia.

### Funkcje danych
| Funkcja | Argumenty | Zwraca | Szablony |
|---|---|---|---|
| `get_areas()` | — | `list[ObszarR2M(slug, nazwa, opis)]` (6: sprzet, systemy, siec, security, wsparcie, dostepy) | index, r2m; ZgloszenieForm, RunbookForm |
| `get_area(slug)` | `slug:str` | `ObszarR2M\|None` | r2m, runbook, partials/zgloszenie |
| `get_tickets(obszar=None)` | `obszar:str\|None` | `list[Zgloszenie(id, obszar, tytul, zglaszajacy:str (imię + inicjał), priorytet, status:"nowe"\|"w_trakcie"\|"zrobione", data:datetime, runbook_id:int\|None)]` | index, r2m, partials/zgloszenia_lista |
| `get_ticket(id)` | `id:int` | `Zgloszenie\|None` | partials/zgloszenie (okno) |
| `get_runbooks()` | — | `list[Runbook(id, tytul, obszar, incydent, kroki:list[str], aktualizacja:date)]` | runbooki |
| `get_runbook(id)` | `id:int` | `Runbook\|None` | runbook, partials/zgloszenie |
| `get_courses()` | — | `list[Kurs(id, nazwa, rodzaj:"certyfikat"\|"kurs", status, postep:int)]` | index, rozwoj |
| `get_cv_versions()` | — | `list[WersjaCV(id, nazwa, plik, data:date, typ_stanowiska, jezyk)]` | szukanie, cv, aplikacje; AplikacjaForm |
| `get_cv_version(id)` | `id:int` | `WersjaCV\|None` | aplikacja |
| `get_applications(status=None)` | `status`: klucz STATUSY_APLIKACJI | `list[Aplikacja(id, firma, stanowisko, data:date, status, wersja_cv_id, list_motywacyjny, ogloszenie_tresc, ogloszenie_link, ogloszenie_zrzut, rekruter:Kontakt\|None, widelki_od, widelki_do, podana_kwota:Decimal\|None, umowa, historia:list[Etap(data, nazwa, notatka)])]` | index, szukanie, cv, aplikacje |
| `get_application(id)` | `id:int` | `Aplikacja\|None` | aplikacja (karta: wysłane CV, kopia ogłoszenia, firma i kontakt, status i historia, pieniądze) |
| `get_market_ranges(stanowisko=None)` | `stanowisko:str\|None` | `list[WidelkiRynkowe(stanowisko, poziom, p25, mediana, p75: Decimal brutto UoP, zrodlo)]` | celowanie, aplikacja; CelowanieForm |
| `get_my_minimum()` | — | `MojeMinimum(koszty_zycia:Decimal, obecne_netto:Decimal, bufor_procent:int)` (koszty życia docelowo z FINANSE) | celowanie |
| `net_from_gross(brutto, forma)` | Decimal, "UoP"\|"B2B"\|"zlecenie" | `Decimal` netto (uproszczone) | aplikacja |
| `gross_for_net(netto, forma)` | Decimal, forma | `Decimal` brutto (uproszczone) | celowanie (przez target_salary) |
| `target_salary(minimum, mediana_brutto_uop, forma, oczekiwane_netto=None)` | MojeMinimum, Decimal, str, Decimal\|None | `dict{min_netto, rynek_netto, cel_netto, cel_brutto: Decimal, porownanie: list[(kod, nazwa, brutto, netto)]}` | partials/celowanie_wynik |
| `opening_amount(cel_brutto, narzut_procent=10)` | Decimal, int | `Decimal` (zaokr. do 500) — „ile podać” | partials/celowanie_wynik |

Kalkulator: `GET /praca/szukanie/celowanie/?koszty_zycia=&obecne_netto=&bufor=&stanowisko=<Stanowisko>|<poziom>&forma=&oczekiwane_netto=&narzut=` — z HX-Request zwraca tylko `#celowanie-wynik`.

### POST
| URL | Formularz | Pola |
|---|---|---|
| `/praca/formularz/zgloszenie/` | ZgloszenieForm | obszar, tytul, opis, zglaszajacy, priorytet |
| `/praca/formularz/runbook/` | RunbookForm | tytul, obszar, incydent, kroki (≥ 2 linie) |
| `/praca/formularz/cv/` | WersjaCVForm (multipart) | nazwa, plik (PDF ≤ 5 MB), typ_stanowiska, jezyk |
| `/praca/szukanie/aplikacje/nowa/` | AplikacjaForm (multipart) | firma, stanowisko, data (≤ dziś), wersja_cv, list_motywacyjny, ogloszenie_link, ogloszenie_tresc, ogloszenie_zrzut, rekruter, umowa, widelki_od, widelki_do, podana_kwota |

---

## wiedza

Encje: SCIEZKA, CERTYFIKAT, ZAGADNIENIE (samoocena 1–5), SESJA, MATERIAL; dodatkowo WynikDzialu (egzamin próbny), Umiejetnosc, Platforma, ProjektHomelab, Runbook.

### Funkcje `web/wiedza/mock.py`
| Funkcja | Zwraca | Szablony |
|---|---|---|
| `get_paths()` / `get_path(slug)` | `Sciezka` (slug, nazwa, opis, postep:int %) | index.html, sciezka.html |
| `get_certificates(sciezka=None)` | `list[Certyfikat]` (slug, nazwa, dostawca, sciezka, wersja_egzaminu, status ∈ planowany/w_nauce/zarejestrowany/zdany/niezdany, prog_zdania:int, wersja_wycofywana:date\|None, nowa_wersja, data_egzaminu:datetime\|None, wynik:int\|None, termin_poprawki:date\|None, wazny_do:date\|None, link_odznaki, reguly_odnowienia) | index.html, sciezka.html, partials/cert_pozycja.html |
| `get_certificate(slug)` | `Certyfikat \| None` | certyfikat.html (+ okna) |
| `get_topics(cert)` | `list[Zagadnienie]` (id, cert, dzial, nazwa, samoocena:int 1–5) | certyfikat.html, SamoocenaForm, EgzaminProbnyForm (działy) |
| `get_materials(cert)` | `list[Material]` (id, zagadnienie_id, typ ∈ kurs/lab/ksiazka/fiszki/dokumentacja, tytul, url) | certyfikat.html |
| `get_sessions(cert)` | `list[Sesja]` (id, cert, start, koniec:datetime, temat, zrobiona:bool) | certyfikat.html |
| `get_mock_exam_results(cert)` | `list[WynikDzialu]` (dzial, wynik:int %, prog:int) — „gotowy?” = wszystkie ≥ prog | certyfikat.html |
| `get_skill_map()` | `list[Umiejetnosc]` (nazwa, obszar, poziom:int 1–5, dowody:list[str]) | umiejetnosci.html, DowodForm |
| `get_practice_platforms()` | `list[Platforma]` (nazwa, typ, postep:str, url) | platformy.html |
| `get_homelab_projects()` | `list[ProjektHomelab]` (nazwa, opis, status ∈ dziala/w_budowie/planowany, umiejetnosci:list[str]) | homelab.html |
| `get_runbooks()` / `get_runbook(id)` | `Runbook` (id, tytul, incydent, kroki:list[str], data:date, zrodlo ∈ praca/homelab) | runbooki.html, partials/runbook.html |

Alert wersji: widok pokazuje ostrzeżenie, gdy `wersja_wycofywana` ≤ 120 dni od dziś (backend: śledzenie stron dostawców).

### POST
| URL | Formularz | Pola |
|---|---|---|
| `/wiedza/certyfikat/<slug>/samoocena/` | SamoocenaForm | z_<zagadnienie_id> = 1–5 |
| `/wiedza/certyfikat/<slug>/sesja/` | SesjaForm | data (≥ dziś), godz_od, godz_do (> od), temat, do_kalendarza → blok w kalendarzu |
| `/wiedza/certyfikat/<slug>/egzamin-probny/` | EgzaminProbnyForm | data (≤ dziś), zrodlo, d_<i> = % per dział (kolejność działów z get_topics) |
| `/wiedza/certyfikat/<slug>/rejestracja/` | RejestracjaForm | termin (datetime > teraz), tryb (osrodek/online), numer, koszt → wydarzenie w kalendarzu |
| `/wiedza/certyfikat/<slug>/wynik/` | WynikForm | wynik (zdany/niezdany), procent, wazny_do, link_odznaki, termin_poprawki (wymagany i > dziś przy niezdanym), raport → zdany: certyfikat + przypomnienie o odnowieniu (rzeczy okresowe); niezdany: raport, słabe zagadnienia do fiszek |
| `/wiedza/umiejetnosci/dowod/` | DowodForm | umiejetnosc, poziom 1–5, dowod |
| `/wiedza/runbooki/dodaj/` | RunbookForm | tytul, incydent, kroki (≥ 2 linie), zrodlo |

---

## biblioteka

Encja: POZYCJA (typ ∈ ksiazka/komiks/film/serial/gra, zewnetrzne_id = ISBN / `tmdb:<id>` / `igdb:<id>` / `steam:<appid>`, status, priorytet, kto_polecil, postęp, ocena). Dane z TMDB / IGDB / Steam uzupełnia backend (agent Biblioteka) — frontend ma tylko pola na identyfikatory; przycisk „Importuj ze Steam” wyłączony.

### Funkcje `web/biblioteka/mock.py`
| Funkcja | Zwraca | Szablony |
|---|---|---|
| `get_items(typy=None, status=None)` | `list[Pozycja]` (id, typ, tytul, tworca, rok, gatunki:list[str], status ∈ chce/w_trakcie/ukonczone/porzucone, priorytet:int 1–3, kto_polecil, ocena:int\|None 1–10, zewnetrzne_id; książki: seria, strony, strona; film/serial: dlugosc_min, sezony, sezon, odcinek, odcinki_w_sezonie, nowe_odcinki, zakonczony, obsada, gdzie_obejrzec; gry: platformy, gdzie_posiadam, dlc, tryby, czas_ukonczenia_h, godziny, procent; property postep_procent) | lista.html, partials/lista_pozycji.html, partials/pozycja_wiersz.html |
| `get_item(id)` | `Pozycja \| None` | partials/pozycja.html, partials/postep_form.html |
| `get_in_progress(kategoria)` | `list[Pozycja]` (kategoria ∈ ksiazki/filmy/gry) | index.html |
| `get_genres(kategoria=None)` | `list[str]` | formularze szukania |
| `get_platforms()` / `get_streaming_services()` | `list[str]` | GraForm, SzukajGierForm, SzukajEkranForm |
| `search_books(autor, gatunek, seria, strony_max)` | `list[Pozycja]` | szukaj.html, partials/wyniki.html |
| `search_screen(rodzaj ∈ film/serial/oba, gatunek, gdzie, rok_od, dlugosc_max, obsada, sezony_max, zakonczony ∈ ""/tak/nie)` | `list[Pozycja]`; filtry filmowe dotyczą tylko filmów, serialowe tylko seriali | szukaj_ekran.html, partials/szukaj_ekran_wnetrze.html |
| `search_games(platforma, gatunek, czas_max, tryb)` | `list[Pozycja]` | szukaj.html |
| `get_recommendations(dla_kogo, kategoria, gatunek)` | `list[Pozycja]` (ukończone, ocena ≥ 8) | polecanie.html, partials/polecanie_wyniki.html |
| `get_stats()` | `list[StatystykiKategorii]` (nazwa, wszystkie, ukonczone, w_trakcie, chce, srednia_ocena:float\|None, top_gatunki:list[(str,int)], jednostka:str, ilosc:int) | statystyki.html |

### POST
| URL | Formularz | Pola |
|---|---|---|
| `/biblioteka/ksiazki/dodaj/` | KsiazkaForm | typ (ksiazka/komiks), isbn (walidacja sumy ISBN-10/13), tytul, autor, seria, strony + status, priorytet, kto_polecil |
| `/biblioteka/filmy/dodaj/film/` | FilmForm | tmdb_id, tytul, rok, dlugosc_min + zapis |
| `/biblioteka/filmy/dodaj/serial/` | SerialForm | tmdb_id, tytul, sezony, sezon (≤ sezony), odcinek, sledz_nowe + zapis |
| `/biblioteka/gry/dodaj/` | GraForm | igdb_id, steam_id, tytul, platformy (≥1), gdzie_posiadam, tryby + zapis |
| `/biblioteka/pozycja/<id>/postep/` | PostepForm | zależnie od typu: strona / sezon+odcinek / godziny+procent; status, ocena (wymagana przy ukonczone) |

GET z filtrami: `/biblioteka/<kategoria>/?status=`, `/ksiazki/szukaj/`, `/filmy/szukaj/?rodzaj=`, `/gry/szukaj/`, `/polecanie/?dla_kogo=`.

---

## projekty

Dane: `web/projekty/mock.py`. Typy: `Decimal` dla pH, temperatury i objętości.

### Funkcje (do zastąpienia)
| Funkcja | Argumenty | Zwraca | Szablony |
|---|---|---|---|
| `get_projects()` | — | `list[Projekt(slug:str, nazwa:str, opis:str, status:"aktywny"\|"planowany"\|"wstrzymany", link_app:str)]` | projekty/index.html |
| `get_batches()` | — | `list[PartiaKombuczy]`, najnowsze pierwsze | projekty/dziennik.html |
| `get_batch(id)` | `id:int` | `PartiaKombuczy \| None` (None → 404) | projekty/partials/partia.html |
| `get_current_batch()` | — | `PartiaKombuczy \| None` (partia w fermentacji) | projekty/kombucza.html, projekty/partials/instrukcja.html |
| `get_checklist()` | — | `list[PozycjaSprawdzenia(nazwa:str, rodzaj:"skladnik"\|"sprzet", jest:bool, stan:str)]` (stan z MAGAZYNU) | projekty/partials/instrukcja.html |
| `next_step_for_measurement(ph, plesn, zapach="", smak="")` | `ph:Decimal\|None, plesn:bool, zapach:str, smak:str` | `Decyzja(krok:slug kroku, tytul:str, opis:str, poziom:"ok"\|"uwaga"\|"blad")` | projekty/partials/decyzja.html, kombucza.html |

`PartiaKombuczy`: id:int, numer:str, data_nastawienia:date, herbata:str, cukier_g:int, objetosc_l:Decimal, ph_startowe:Decimal, status:"fermentacja"\|"druga_fermentacja"\|"lodowka"\|"zakonczona"\|"wylana", data_rozlania:date\|None, data_lodowki:date\|None, liczba_butelek:int\|None, dodatki:str, pomiary:list[PomiarKombuczy], notatka:str; property `dzien` (dni od nastawienia).
`PomiarKombuczy`: data:date, dzien:int, ph:Decimal, temp_c:Decimal, zapach:"octowy"\|"neutralny"\|"dziwny", wyglad:"nowy_scoby"\|"osad"\|"plesn", smak:"za_slodka"\|"ok"\|"za_kwasna"\|"", plesn:bool.

Reguła `next_step_for_measurement`: pleśń lub zapach „dziwny” → `wylej`; brak pH → `kontrola`; pH > 4,2 → `fermentuj-dalej`; pH < 2,5 → `za-kwasna`; smak za słodki → `fermentuj-dalej`; smak OK → `rozlanie`; inaczej → `kontrola` („spróbuj smaku”).

### POST (wszystkie przez `zapis_stub`)
URL `/projekty/kombucza/krok/<slug>/`, formularz zależny od kroku:
| slug | formularz | pola |
|---|---|---|
| dokup | DokupForm | pozycje (lista nazw brakujących → lista zakupów MAGAZYN) |
| mycie | MycieForm | sloik, lyzki, butelki (wszystkie wymagane, bool) |
| nastawienie | NastawienieForm | data (nie w przyszłości), herbata, cukier_g, objetosc_l, ph_startowe (≤ 4,0), temp_c (18–30), przypomnienie (bool → KALENDARZ, dzień 7) |
| kontrola | PomiarForm | data, dzien, ph, temp_c, zapach, wyglad, smak (od dnia 7), notatka; po zapisie pokazuje Decyzja |
| rozlanie | RozlanieForm | data, liczba_butelek, dodatki, wolne_miejsce (wymagane), rozcienczona |
| druga-fermentacja | DrugaFermentacjaForm | dni (0–3), odgazowanie |
| lodowka | LodowkaForm | data, spozyc_do (≤ data + 30 dni) |
| scoby | ScobyForm | data, plyn_procent, kolejna_porcja (→ RZECZY OKRESOWE) |
| wylej | WylejForm | powod, wyparzone (wymagane) |
Kroki bez formularza: sprawdzenie, fermentuj-dalej, za-kwasna.

GET HTMX `/projekty/kombucza/podpowiedz/?ph=&wyglad=&zapach=&smak=` → `next_step_for_measurement` (wyglad=plesn → plesn=True).

---

## wycieczki

Dane: `web/wycieczki/mock.py`. Kwoty `Decimal` (filtr `pln`). Google Place ID to tylko zapisany tekst, bez integracji.

### Funkcje (do zastąpienia)
| Funkcja | Argumenty | Zwraca | Szablony |
|---|---|---|---|
| `get_trips()` | — | `list[Wyjazd]` | wycieczki/index.html, formularz UzyjWPlanieForm |
| `get_trip(id)` | `id:int` | `Wyjazd \| None` (None → 404) | wyjazd.html, planowanie.html, plan_dnia.html, pakowanie.html, po_wyjezdzie.html, rozliczenie.html, partials/wyjazd_naglowek.html |
| `get_day_plan(wyjazd_id)` | `int` | `list[PunktPlanu(dzien:date, godzina:time, nazwa:str, miejsce_id:int\|None, notatka:str)]` posortowane | wyjazd.html, plan_dnia.html |
| `get_packing_list(wyjazd_id)` | `int` | `list[PozycjaPakowania(nazwa:str, kategoria:str, spakowane:bool, z_magazynu:str)]` (szablon z RZECZY OKRESOWE, lokalizacja z MAGAZYNU) | wyjazd.html, pakowanie.html |
| `get_trip_costs(wyjazd_id)` | `int` | `list[PozycjaKosztow(kategoria:str, plan:Decimal, faktycznie:Decimal\|None)]`; property `roznica` | wyjazd.html, rozliczenie.html, RozliczenieForm |
| `get_rating_scale()` | — | `dict[int 1–10, str opis]` | ocena.html, partials/skala.html, miejsce.html, kalibracja.html, OcenaForm, KalibracjaForm |
| `get_criteria(typ)` | `"restauracja"\|"miejsce"` | `list[(klucz:str, nazwa:str)]` | OcenaForm (pola `k_<klucz>` 1–10), miejsce.html |
| `get_place(id)` | `int` | `Miejsce \| None` | miejsce.html, partials/decyzja_miejsca.html, partials/zamknij.html, uzyj.html |
| `get_places(typ=None)` | `str\|None` | `list[Miejsce]` | OcenaForm, PunktPlanuForm, plan_dnia.html |
| `get_ratings(miejsce_id)` | `int` | `list[Ocena]` najnowsze pierwsze (każda wizyta osobno) | miejsce.html |
| `search_rated_places(miasto="", min_ocena=None, wrocilbym="", ocena_od=None, typ="")` | str, int\|None, str, date\|None, str | `list[MiejsceZOcena(miejsce:Miejsce, ostatnia:Ocena, wizyt:int, srednia:Decimal)]`; property `ocena_stara` (> 2 lata) | baza.html, partials/baza_wyniki.html |
| `get_cities()` | — | `list[str]` | FiltrBazyForm |
| `get_calibration()` | — | `list[(Miejsce wzorcowe, list[Ocena])]` | kalibracja.html, KalibracjaForm |

Encje:
- `Wyjazd`: id:int, nazwa:str, miasto:str, z_kim:str, status:"pomysl"\|"planowany"\|"w_trakcie"\|"zakonczony", od/do:date\|None, budzet:Decimal\|None, koszt_faktyczny:Decimal\|None, transport:str, nocleg:str, notatki:str, zdjecia:list[str].
- `Miejsce`: id:int, nazwa:str, miasto:str, typ:"restauracja"\|"miejsce", place_id:str, status:"dziala"\|"do_sprawdzenia"\|"zamkniete", wzorcowe:bool.
- `Ocena`: id:int, miejsce_id:int, wyjazd_id:int\|None, data:date, ocena:int 1–10, kryteria:dict[str,int], wrocilbym:"tak"\|"moze"\|"nie", sezon:str, z_kim:str, zamowione:str, zaplacone:Decimal\|None, zdjecie:str, opis:str.
Stała `LATA_DO_SPRAWDZENIA = 2`: ocena starsza → „do sprawdzenia”.

### POST (wszystkie przez `zapis_stub`)
| URL | formularz | pola |
|---|---|---|
| `/wycieczki/pomysl/` | PomyslForm | nazwa, miasto, z_kim, notatki |
| `/wycieczki/wyjazd/<id>/planowanie/` | PlanowanieForm | od, do (≥ od), budzet, transport, nocleg, do_kalendarza (→ KALENDARZ kilkudniowe), budzet_do_finansow (→ FINANSE) |
| `/wycieczki/wyjazd/<id>/plan-dnia/` | PunktPlanuForm | dzien (w terminie wyjazdu), godzina, nazwa, miejsce (id\|None) |
| `/wycieczki/wyjazd/<id>/pakowanie/` | PakowanieForm | spakowane (lista nazw) |
| `/wycieczki/wyjazd/<id>/po-wyjezdzie/` | PoWyjezdzieForm (multipart) | notatki, zdjecia (pliki: JPG/PNG/HEIC/WEBP, ≤ 15 MB) |
| `/wycieczki/wyjazd/<id>/rozliczenie/` | RozliczenieForm | koszt_<kategoria> (Decimal, każde wymagane), do_finansow (→ FINANSE, TRANSAKCJA) |
| `/wycieczki/ocena/<typ>/` | OcenaForm (multipart) | miejsce (id) albo nowe_miejsce + miasto, place_id (tekst), k_<kryterium> 1–10, ocena 1–10, wrocilbym, data (nie w przyszłości), sezon, z_kim, zamowione (tylko restauracja), zaplacone, zdjecie, opis. Zapis = nowa OCENA, bez nadpisywania |
| `/wycieczki/miejsce/<id>/zamknij/` | ZamknijForm | potwierdzenie (wymagane), notatka → MIEJSCE.status = "zamkniete" |
| `/wycieczki/miejsce/<id>/uzyj/` | UzyjWPlanieForm | wyjazd (id), dzien (w terminie), godzina, sprawdzone (wymagane, gdy ocena stara) → nowy PunktPlanu |
| `/wycieczki/kalibracja/` | KalibracjaForm | miejsce (wzorcowe), ocena 1–10, uwagi |

GET HTMX: `/wycieczki/baza/?miasto=&typ=&min_ocena=&wrocilbym=&ocena_od=` (wyniki), `/wycieczki/miejsce/<id>/?dziala=tak|nie` (fragment decyzji), `/wycieczki/ocena/skala/` (okno), `/wycieczki/miejsce/<id>/zamknij/` (okno).

---

## nieruchomosc

Mock: `web/nieruchomosc/mock.py`. Encje: MIESZKANIE, NAJEM (najemca → KONTAKT), WPLATA, OFERTA, DZIALKA + pomocnicze (Usterka, KosztStaly, DokumentNieruchomosci, TerminNieruchomosci, Wyposazenie, OgloszenieNajmu, EtapBudowy, PlanDomu). Kwoty `Decimal`.

| Funkcja | Argumenty | Zwraca | Szablony |
|---|---|---|---|
| `get_summary()` | — | `dict(usterki_otwarte:int, zalegle_wplaty:int, zalegle_kwota:Decimal, nowe_oferty:int, dzialki_do_analizy:int, najblizszy_termin:TerminNieruchomosci)` | index.html |
| `get_current_flat()` | — | `Mieszkanie(id, nazwa, adres, metraz:Decimal, stan, obecne:bool, wynajete:bool)` | obecne.html |
| `get_fixed_costs()` | — | `[KosztStaly(nazwa, kwota:Decimal, dzien_platnosci:int)]` | obecne.html |
| `get_documents()` | — | `[DokumentNieruchomosci(nazwa, typ, wazny_do:date|None)]` | obecne.html |
| `get_deadlines()` | — | `[TerminNieruchomosci(nazwa, data, rodzaj)]` | obecne.html, index.html |
| `get_equipment()` | — | `[Wyposazenie(nazwa, pokoj, gwarancja_do)]` (z MAGAZYNU) | obecne.html |
| `get_faults(mieszkanie_id=None)` | int|None | `[Usterka(id, mieszkanie_id, opis, zgloszono:date, status:"zgloszone"|"w_naprawie"|"zrobione", od_najemcy, kto_naprawia, koszt:Decimal|None, zdjecie)]` | obecne.html, usterki.html, mieszkanie.html, partials/usterki_lista.html |
| `get_fault(id)` | int | `Usterka|None` | partials/usterka.html |
| `get_my_flats()` | — | `[Mieszkanie]` (na wynajem) | wynajem.html, usterki.html |
| `get_flat(id)` | int | `Mieszkanie|None` | mieszkanie.html, wplaty.html, najem_form.html |
| `get_rental(mieszkanie_id)` | int | `Najem(id, mieszkanie_id, najemca_id, czynsz, dzien_platnosci, kaucja, od, do, protokol_zdawczy)|None` | wynajem.html, mieszkanie.html, najem_form.html |
| `get_tenant(najem)` | Najem | `wspolne.Kontakt` (tylko imię, nazwisko, telefon; w UI skrócone/maskowane) | wynajem.html, mieszkanie.html |
| `get_payments(najem_id, status=None)` | int, "zaplacone"|"zalegle"|None | `[Wplata(id, najem_id, za_miesiac:date, kwota, status, data_wplaty)]` | mieszkanie.html, partials/wplaty.html |
| `get_payment(id)` | int | `Wplata|None` | partials/form_dialog.html (przypomnienie) |
| `get_listing(mieszkanie_id)` | int | `OgloszenieNajmu(mieszkanie_id, portal, opublikowano, ogladania:[(date, kandydat_skrot)])|None` | mieszkanie.html |
| `get_offers(status=None)` | str|None | `[Oferta(id, tytul, adres, cena, metraz, czynsz_rynkowy, koszty_miesieczne, zrodlo, status, dodano, powod_odrzucenia)]` | oferty.html, partials/oferty_lista.html |
| `get_offer(id)` | int | `Oferta|None` | oferta.html, ogledziny.html, zakup.html |
| `analyze_offer(cena, metraz, czynsz_rynkowy, koszty_miesieczne, miesiace_najmu=11, podatek_proc=8.5)` | Decimal… | `AnalizaOferty(cena_za_m2, przychod_roczny, koszty_roczne, zysk_roczny, rentownosc_brutto, rentownosc_netto, zwrot_lat, oplaca_sie:bool, prog_netto)` | partials/analiza.html, oferty_lista.html |
| `get_plots(status=None)` | str|None | `[Dzialka(id, lokalizacja, powierzchnia_m2, cena, mpzp, media:[str], dojazd, ksztalt, grunt, zrodlo, status, powod_odrzucenia)]` | dom.html |
| `get_plot(id)` | int | `Dzialka|None` | dzialka.html |
| `analyze_plot(d)` | Dzialka | `([OcenaKryterium(kryterium, wartosc, ok:bool)], pasuje:bool)` | dzialka.html, dom.html |
| `get_house_plan()` | — | `PlanDomu(budzet, projekt, pozwolenia:[(dok, status)], harmonogram:[(etap, date)])` | dom.html, plan.html, budowa.html |
| `get_build_stages()` | — | `[EtapBudowy(nazwa, status, wykonawca, koszt_plan, koszt_fakt, odbior)]` | budowa.html, plan.html |
| `get_moving_protocol()` | — | `[(nazwa:str, zrobione:bool)]` | przeprowadzka.html |

GET z podglądem na żywo: `/nieruchomosc/oferty/kalkulator/?cena&metraz&czynsz_rynkowy&koszty_miesieczne&miesiace_najmu` → fragment `partials/analiza.html`.

POST (wszystkie przez `zapis_stub`):

| URL | Formularz | Pola / walidacja |
|---|---|---|
| `/nieruchomosc/usterki/dodaj/` | `UsterkaForm` (multipart) | mieszkanie, opis, data (nie w przyszłości), zdjecie (jpg/png/heic/pdf ≤10 MB), od_najemcy |
| `/nieruchomosc/usterki/<id>/` | `StatusUsterkiForm` | status; w_naprawie → kto_naprawia wymagane; zrobione → koszt wymagany |
| `/nieruchomosc/mieszkanie/<id>/najem/` | `NajemForm` (multipart) | najemca (KONTAKT rola najemca), czynsz, dzien_platnosci 1–28, kaucja (≤3× czynsz), od, do (>od), protokol |
| `/nieruchomosc/mieszkanie/<id>/ogloszenie/` | `OgloszenieForm` | portal, cena, opis, ogladanie |
| `/nieruchomosc/wplaty/<id>/przypomnij/` | `PrzypomnienieNajemcyForm` | kanal sms/email, tresc (wysyłka po stronie backendu/agenta) |
| `/nieruchomosc/oferty/<id>/ogledziny/` | `OgledzinyForm` | data, stan, ksiega_ok, wspolnota_ok, notatki, decyzja (kupuje wymaga ksiega_ok i wspolnota_ok) |
| `/nieruchomosc/oferty/<id>/zakup/` | `ZakupForm` | cena_koncowa, finansowanie, wklad_wlasny (wymagany przy kredycie), notariusz, termin_aktu (≥ dziś) |
| `/nieruchomosc/oferty/<id>/odrzuc/` | `OdrzucForm` | powod |
| `/nieruchomosc/dzialki/<id>/odrzuc/` | `OdrzucForm` | powod |
| `/nieruchomosc/dom/budowa/dodaj/` | `EtapForm` | nazwa, wykonawca, koszt_plan, odbior |

---

## homebase

Mock: `web/homebase/mock.py`. Wszystkie funkcje bez efektów ubocznych; zastąpić zapytaniami.

| Funkcja | Argumenty | Zwraca | Szablony |
|---|---|---|---|
| `get_base_location()` | — | `LokalizacjaBazowa(adres: str, strefa_czasowa: str, domyslne_miejsce_wydarzen: str)` | homebase/index.html, lokalizacja.html (initial formularza) |
| `get_other_places()` | — | `[MiejscePobytu(id: int, nazwa: str, typ: str, adres: str, od: date|None, do: date|None)]` | homebase/miejsca.html |
| `get_chores()` | — | `[Obowiazek(id: int, nazwa: str, rodzaj: str, co_ile_dni: int, ostatnio: date, pokoj: str; @nastepny: date, @zalegly: bool)]` | homebase/obowiazki.html |
| `get_network_devices()` | — | `[UrzadzenieSieci(id, nazwa, typ, adres_ip: str, status: "ok"|"uwaga"|"blad", uwagi: str)]` — bez haseł/kluczy | homebase/siec.html |
| `get_smart_devices()` | — | `[UrzadzenieSmart(id, nazwa, pokoj, rodzaj, status, elektronika_id: int|None)]` (widok filtruje `?status=`) | homebase/smart.html, partials/smart_lista.html |
| `get_today_dashboard()` | — | `[PozycjaDashboardu(modul: app_name, tytul: str, szczegol: str, pilne: bool)]` | homebase/index.html |

Kontakty (`kontakty.html`, filtr `?rola=`) i miejsca (`pokoje.html`) pochodzą z `wspolne.services` i z bazą zapisują się naprawdę.

POST (wszystkie przez `zapis_stub`; okna przez `homebase/partials/form_dialog.html`):

| URL | Formularz | Pola / walidacja |
|---|---|---|
| `/homebase/lokalizacja/` | `LokalizacjaBazowaForm` | adres, strefa_czasowa (musi być poprawną strefą IANA), domyslne_miejsce_wydarzen |
| `/homebase/miejsca/dodaj/` | `MiejscePobytuForm` | nazwa, typ, adres, od, do (do ≥ od; wyjazd wymaga od) |
| `/homebase/obowiazki/dodaj/` | `ObowiazekForm` | nazwa, rodzaj, co_ile_dni (≥1), pokoj |
| `/homebase/obowiazki/<id>/zrobione/` | `WykonanoForm` | obowiazek_id, data |
| `/homebase/kontakty/dodaj/`, `kontakty/<id>/edytuj/` | `KontaktForm` | imie, nazwisko, rola, telefon (regex), email; wymagany telefon albo e-mail (**zapis w bazie**) |
| `/homebase/pokoje/dodaj/` (`?w=<id>` podpowiada rodzica), `pokoje/<id>/edytuj/` | `PokojForm` | nazwa, poziom, rodzic (większy od poziomu; dom bez rodzica), kod_qr (unikalny) (**zapis w bazie**) |
| `/homebase/kontakty/<id>/usun/`, `/homebase/pokoje/<id>/usun/` | — | potwierdzenie; miejsca z zawartością nie da się usunąć |

---

## elektronika

Sekcja „baza danych” w docs nie definiuje encji Elektroniki — kształty zaproponowane w `web/elektronika/mock.py`:
URZADZENIE `Urzadzenie(id, nazwa, typ: komputer|telefon|siec|peryferia, model, nr_seryjny, specyfikacja: dict[str,str], konfiguracja: str (bez haseł), przedmiot_id → magazyn.PRZEDMIOT|None, data_zakupu)`;
CZYNNOSC_SERWISOWA `CzynnoscSerwisowa(id, urzadzenie_id, rodzaj: czyszczenie|bateria|firmware|inne, opis, co_ile_dni|None, ostatnio: date|None, zadanie_okresowe_id → RZECZY OKRESOWE)` + `nastepny`, `zalegle`;
PROJEKT_DIY `ProjektDIY(id, nazwa, opis, status: pomysl|w_trakcie|zrobione|wstrzymane, czesci: list[(nazwa, mam: bool)], budzet: Decimal|None, projekt_id → PROJEKTY|None)`;
POZYCJA_WISHLISTY `PozycjaWishlisty(id, nazwa, priorytet: wysoki|sredni|niski, cena_docelowa, ceny: list[CenaOferty(sklep, cena, sprawdzono, link)], notatka, moze_byc_prezentem: bool)` (flaga → źródło automatyczne w Prezentach) + `najtaniej`, `ponizej_celu`.

| Funkcja | Argumenty | Zwraca | Szablony |
|---|---|---|---|
| get_devices | typ=None | list[Urzadzenie] | index, sprzet, partials/sprzet_lista, serwis (mapa id) |
| get_device | id | Urzadzenie\|None | karta, urzadzenie_form, partials/serwis_form, wykonano_form |
| get_service | urzadzenie_id=None | list[CzynnoscSerwisowa] (od najbliższego terminu) | index, karta, serwis, partials/serwis_tabela |
| get_service_item | id | CzynnoscSerwisowa\|None | partials/wykonano_form |
| get_diy_projects | status=None | list[ProjektDIY] | index, diy, partials/diy_lista |
| get_diy_project | id | ProjektDIY\|None | (zarezerwowane) |
| get_wishlist | — | list[PozycjaWishlisty] (wg priorytetu) | index, do_kupienia |
| get_wishlist_item | id | PozycjaWishlisty\|None | (zarezerwowane) |
Korzysta też z magazyn.mock: get_item, get_item_warranty, get_items (karta, UrzadzenieForm).

### POST-y (dziś → „Zapis niezaimplementowany (backend)”)
- `/elektronika/sprzet/dodaj/`, `/elektronika/sprzet/<id>/edytuj/` UrzadzenieForm: nazwa, typ, model, nr_seryjny, data_zakupu, specyfikacja (dict z linii „k: v”), konfiguracja (odrzuca hasła), przedmiot(int|None)
- `/elektronika/sprzet/<id>/serwis/` SerwisForm: rodzaj, opis, powtarzaj(bool), co_ile_dni, ostatnio → CZYNNOSC_SERWISOWA (+ ZADANIE_OKRESOWE gdy powtarzaj)
- `/elektronika/serwis/<id>/wykonano/` WykonanoForm: data, notatka → ostatnio=data (+ WYKONANIE w Rzeczach okresowych)
- `/elektronika/diy/dodaj/` ProjektDIYForm: nazwa, opis, status, czesci (list[(nazwa, mam)]), budzet, do_projektow(bool)
- `/elektronika/do-kupienia/dodaj/` WishlistForm: nazwa, priorytet, cena_docelowa, linki (list[str] URL), notatka, moze_byc_prezentem → POZYCJA_WISHLISTY; worker sprawdza ceny

