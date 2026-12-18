# NocturneForge — kontekst stacku dla frontendu

Skrót decyzji z dokumentu „NocturneForge — stack technologiczny”. Dotyczy tylko tego, co wpływa na interfejs.

## Architektura
- Osobisty system jednej osoby na VPS w GCP (Compute Engine, Docker Compose). Publicznie tylko port 443 przez Caddy.
- **Django 6.1 + HTMX**: interfejs WWW, logowanie, panel admina, formularze. Szablony renderowane po stronie serwera,
  bez osobnego projektu w JavaScripcie i bez kroku budowania (brak npm).
- **django-htmx 1.29**: `request.htmx` z middleware, tag `{% htmx_script %}` ładuje htmx z paczki (bez CDN).
- **FastAPI**: osobna usługa, API dla agentów, aplikacji na telefon i serwera MCP. Frontend jej nie wywołuje.
- **PostgreSQL**: jedna baza. Schematem zarządzają wyłącznie migracje Django (backend, nie część tego zadania).
- **Agent przepisów na PC**: SQL Server Express (T-SQL), osobny program, poza interfejsem.
- **LLM**: tylko Claude API + MCP (backend). W interfejsie najwyżej pole „Szybkie dodanie z tekstu”.
- Telefon: na start interfejs jako PWA + powiadomienia push (FCM). Interfejs musi działać na wąskim ekranie.

## Moduły i aplikacje Django
| Strona diagramu | Aplikacja |
| --- | --- |
| (layout, wspólne tabele, status agentów) | wspolne |
| KALENDARZ | kalendarz |
| MAGAZYN | magazyn |
| Biblioteka | biblioteka |
| RZECZY DO ROBIENIA CO JAKIŚ OKRES | rzeczy_okresowe |
| WIEDZA | wiedza |
| JEDZENIE | jedzenie |
| Wycieczki | wycieczki |
| NIERUCHOMOSC | nieruchomosc |
| Praca_i_planowanie | planowanie |
| PRACA | praca |
| Projekty | projekty |
| TRENING | trening |
| Finanse | finanse |
| HomeBase | homebase |
| Elektronika | elektronika |
| Security | brak aplikacji: zasady poniżej |
| AGENCI | strona statusu w aplikacji wspolne |

## Zasady bezpieczeństwa, które dotyczą interfejsu
- Powiadomienia i podglądy bez szczegółów wrażliwych (np. przypomnienie o leku bez nazwy leku).
- Pola wrażliwe (leki, najemcy, kontakty, finanse, dokumenty) pokazywane tylko po zalogowaniu; w listach skracane.
- Dane innych osób (najemcy, rekruterzy, wypożyczający): tylko potrzebne pola.
- Logowanie z limitem prób (django-axes, konfiguracja w backendzie).
- Żadnych sekretów w szablonach ani w JavaScripcie.

## Ustawienia ogólne
- Język interfejsu: polski (`LANGUAGE_CODE = "pl"`), strefa czasowa `Europe/Warsaw`, `USE_TZ = True`.
- Formaty: daty `dd.mm.rrrr`, godziny 24h, kwoty w PLN z separatorem tysięcy spacją.
