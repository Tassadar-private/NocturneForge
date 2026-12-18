# NocturneForge — ekrany modułów

Wyciąg z diagramu NocturneForge v0.1.13 (.drawio), wygenerowany automatycznie.
Każda sekcja to jedna strona diagramu. **Elementy** są w kolejności z góry na dół;
**Przejścia** to strzałki diagramu, w nawiasie etykieta strzałki (np. odpowiedź na pytanie z rombu).
Element zakończony znakiem zapytania to decyzja; tekst po nazwie elementu to jego pola lub opcje.

## KALENDARZ
Aplikacja Django: `kalendarz`

### Elementy
- Wydarzenie kilkugodzinne start + koniec, domyślnie homebase
- Jednodniowe okresowe jak wyżej + reguła powtarzania
- Dodawanie wydarzeń wybór rodzaju
- Wydarzenie kilkudniowe start i koniec z godziną, miejsce pobytu
- Wspólny formularz pliki, przypomnienia, kategoria, kalendarz
- Całodniowe zakres dat, miejsce pobytu
- Sprawdzanie dostępności wolne terminy w zakresie
- Szybkie dodanie z tekstu lub szablon
- Jak mi działać
- KALENDARZ
- Rozwiązanie konfliktu przesuń / zapisz mimo to / wstępne
- Edycja wydarzeń
- Edycja detali przy kilku: tylko wspólne pola
- Weryfikacja i walidacja czas, strefa, duplikaty
- Sprawdzenie konfliktów pomijane, gdy czas bez zmian
- Konflikt?
- Zakres zmiany to / to i następne / wszystkie
- Cykliczne?
- Wybrana akcja
- Przesunięcie wydarzenia
- Wybrane wydarzenia lista, wyniki wyszukiwania, widok tygodnia
- Nowy termin data, przeciąganie lub +X h
- Usuń wydarzenia
- Zapis do kalendarza z kontrolą etag i kolejką
- Po zapisie przypomnienia, bufor, log, cofnij
- Usuwanie potwierdzenie
- Search events tekst, zakres dat, kategoria

### Przejścia
- KALENDARZ → Dodawanie wydarzeń wybór rodzaju
- KALENDARZ → Edycja wydarzeń
- KALENDARZ → Przesunięcie wydarzenia
- KALENDARZ → Usuń wydarzenia
- KALENDARZ → Search events tekst, zakres dat, kategoria
- KALENDARZ → Sprawdzanie dostępności wolne terminy w zakresie
- KALENDARZ → Jak mi działać
- Dodawanie wydarzeń wybór rodzaju → Wydarzenie kilkugodzinne start + koniec, domyślnie homebase
- Dodawanie wydarzeń wybór rodzaju → Jednodniowe okresowe jak wyżej + reguła powtarzania
- Dodawanie wydarzeń wybór rodzaju → Wydarzenie kilkudniowe start i koniec z godziną, miejsce pobytu
- Dodawanie wydarzeń wybór rodzaju → Całodniowe zakres dat, miejsce pobytu
- Szybkie dodanie z tekstu lub szablon → Wspólny formularz pliki, przypomnienia, kategoria, kalendarz
- Wydarzenie kilkugodzinne start + koniec, domyślnie homebase → Wspólny formularz pliki, przypomnienia, kategoria, kalendarz
- Jednodniowe okresowe jak wyżej + reguła powtarzania → Wspólny formularz pliki, przypomnienia, kategoria, kalendarz
- Wydarzenie kilkudniowe start i koniec z godziną, miejsce pobytu → Wspólny formularz pliki, przypomnienia, kategoria, kalendarz
- Całodniowe zakres dat, miejsce pobytu → Wspólny formularz pliki, przypomnienia, kategoria, kalendarz
- Sprawdzanie dostępności wolne terminy w zakresie → Wspólny formularz pliki, przypomnienia, kategoria, kalendarz (wybrany wolny termin)
- Wspólny formularz pliki, przypomnienia, kategoria, kalendarz → Weryfikacja i walidacja czas, strefa, duplikaty
- Edycja wydarzeń → Wybrane wydarzenia lista, wyniki wyszukiwania, widok tygodnia
- Przesunięcie wydarzenia → Wybrane wydarzenia lista, wyniki wyszukiwania, widok tygodnia
- Usuń wydarzenia → Wybrane wydarzenia lista, wyniki wyszukiwania, widok tygodnia
- Search events tekst, zakres dat, kategoria → Wybrane wydarzenia lista, wyniki wyszukiwania, widok tygodnia (wybór z wyników)
- Wybrane wydarzenia lista, wyniki wyszukiwania, widok tygodnia → Cykliczne?
- Cykliczne? → Zakres zmiany to / to i następne / wszystkie (tak)
- Cykliczne? → Wybrana akcja (nie)
- Zakres zmiany to / to i następne / wszystkie → Wybrana akcja
- Wybrana akcja → Edycja detali przy kilku: tylko wspólne pola (edycja)
- Wybrana akcja → Nowy termin data, przeciąganie lub +X h (przesunięcie)
- Wybrana akcja → Usuwanie potwierdzenie (usunięcie)
- Edycja detali przy kilku: tylko wspólne pola → Weryfikacja i walidacja czas, strefa, duplikaty
- Nowy termin data, przeciąganie lub +X h → Weryfikacja i walidacja czas, strefa, duplikaty
- Weryfikacja i walidacja czas, strefa, duplikaty → Sprawdzenie konfliktów pomijane, gdy czas bez zmian
- Sprawdzenie konfliktów pomijane, gdy czas bez zmian → Konflikt?
- Konflikt? → Zapis do kalendarza z kontrolą etag i kolejką (nie)
- Konflikt? → Rozwiązanie konfliktu przesuń / zapisz mimo to / wstępne (tak)
- Rozwiązanie konfliktu przesuń / zapisz mimo to / wstępne → Sprawdzenie konfliktów pomijane, gdy czas bez zmian (po korekcie)
- Usuwanie potwierdzenie → Zapis do kalendarza z kontrolą etag i kolejką
- Zapis do kalendarza z kontrolą etag i kolejką → Po zapisie przypomnienia, bufor, log, cofnij

## MAGAZYN
Aplikacja Django: `magazyn`

### Elementy
- Koniec z opcją cofnij
- Dodać do listy zakupów?
- Poniżej minimum?
- Archiwum dokumentów paragon zostaje
- Ma dokumenty?
- Zapis ruchu w historii przedmiot zostaje z ilością 0
- Dlaczego przeterminowane, zepsute, inne
- Komu i za ile opcjonalnie
- Korekta nie liczy się do statystyk
- Przejście do Wypożyczeń
- Powód
- Ilość całość albo część
- Wybór partii domyślnie najkrótsza data
- Kilka partii?
- Maile z zamówieniami Gmail API, faktura PDF
- Wybór rzeczy skan, wyszukiwarka, lista
- Szkice do zatwierdzenia poprawka i akceptacja
- Link do produktu nazwa, zdjęcie, cena, EAN
- USUWANIE Z MAGAZYNU
- Status aktywna / kończy się / wygasła
- Lista sortowana po końcu ochrony
- Przedmiot już jest?
- Metoda dodania
- Gwarancja?
- Nowy przedmiot nazwa, kategoria, zdjęcie, minimum
- DODAWANIE DO MAGAZYNU
- Dokumenty paragon, nr seryjny, terminy
- Skanowanie paragonu zdjęcie, rozpoznanie pozycji
- Terminy gwarancja producenta, reklamacja w sklepie
- Wybór lokalizacji lista lub skan QR półki
- Nowa partia ilość, data ważności, cena
- Dodaj gwarancję do istniejącej rzeczy
- Dokumenty paragon, faktura PDF, nr seryjny
- Przypomnienia np. 30 dni przed końcem
- Zapis + ruch w historii
- Zapis
- Manualne wpisanie formularz
- Zgłoszone przypomnienie gdy brak odpowiedzi
- Co robisz?
- RZECZY Z GWARANCJĄ
- Lista zakupów odhaczone pozycje
- MAGAZYN MODUŁ
- Status
- W naprawie
- Opis zgłoszenia usterka, gdzie, data, nr zgłoszenia
- Wybór rzeczy tylko z ważną ochroną
- Zgłoś reklamację / naprawę
- Naprawione / wymienione zaktualizuj terminy
- Komu osoba z kontaktów, mail, telefon
- Co wybór z magazynu lub skan QR
- Archiwum wygasłe i zakończone
- Kto wypożycza?
- Po zapisie status rzeczy, termin w kalendarzu, przypomnienia
- Walidacja inputu data w przyszłości, rzecz dostępna
- Termin i przypomnienia data zwrotu, jak często przypominać
- WYPOŻYCZENIA
- Zapis do tabeli loans kierunek: ode mnie / od kogoś
- Stan przy wydaniu zdjęcie, notatka
- Nowe wypożyczenie
- Odrzucone notatka, dalsze kroki
- SZUKANIE RZECZY
- Od kogo / komu oddać osoba z kontaktów
- Co nazwa, zdjęcie, opcjonalnie do magazynu
- Zamknięcie rzecz wraca na miejsce, przypomnienia anulowane
- Sposób szukania
- Wybór wypożyczenia lista aktywnych lub skan QR
- Stan przy zwrocie zdjęcie, uwagi
- Akcja
- Zwrot
- Nowa data zwrotu przeliczenie przypomnień
- Przedłużenie terminu
- Lista aktywnych po terminie na górze
- Wpisanie nazwy podpowiedzi przy pisaniu, literówki OK
- Skan QR lub EAN przedmiot albo pudełko
- Filtr kategoria, tag, lokalizacja
- Ile wyników?
- Lista wyników nazwa, lokalizacja, ilość
- Brak w magazynie
- Było kiedyś?
- Karta przedmiotu
- Lokalizacja Mieszkanie › Pokój › Szafa › Półka
- Historia zużyte, wyrzucone, wypożyczone komu
- Podpowiedzi podobne nazwy, dodaj do magazynu
- Zdjęcia przedmiotu i miejsca
- Status ilość, partie, wypożyczone komu
- Co dalej?
- Tylko sprawdzenie zamknij, bez zmian
- Zużyj / wydaj
- Przenieś
- Wypożycz
- Nie ma tam popraw lokalizację

### Przejścia
- DODAWANIE DO MAGAZYNU → Metoda dodania
- Metoda dodania → Maile z zamówieniami Gmail API, faktura PDF
- Metoda dodania → Link do produktu nazwa, zdjęcie, cena, EAN
- Metoda dodania → Skanowanie paragonu zdjęcie, rozpoznanie pozycji
- Metoda dodania → Manualne wpisanie formularz
- Metoda dodania → Lista zakupów odhaczone pozycje
- Maile z zamówieniami Gmail API, faktura PDF → Szkice do zatwierdzenia poprawka i akceptacja
- Link do produktu nazwa, zdjęcie, cena, EAN → Szkice do zatwierdzenia poprawka i akceptacja
- Skanowanie paragonu zdjęcie, rozpoznanie pozycji → Szkice do zatwierdzenia poprawka i akceptacja
- Szkice do zatwierdzenia poprawka i akceptacja → Przedmiot już jest?
- Manualne wpisanie formularz → Przedmiot już jest?
- Lista zakupów odhaczone pozycje → Nowa partia ilość, data ważności, cena (przedmiot znany)
- Przedmiot już jest? → Nowa partia ilość, data ważności, cena (tak)
- Przedmiot już jest? → Nowy przedmiot nazwa, kategoria, zdjęcie, minimum (nie)
- Nowy przedmiot nazwa, kategoria, zdjęcie, minimum → Nowa partia ilość, data ważności, cena
- Nowa partia ilość, data ważności, cena → Wybór lokalizacji lista lub skan QR półki
- Wybór lokalizacji lista lub skan QR półki → Gwarancja?
- Gwarancja? → Dokumenty paragon, nr seryjny, terminy (tak)
- Gwarancja? → Zapis + ruch w historii (nie)
- Dokumenty paragon, nr seryjny, terminy → Zapis + ruch w historii
- WYPOŻYCZENIA → Akcja
- Akcja → Nowe wypożyczenie
- Akcja → Zwrot
- Akcja → Przedłużenie terminu
- Akcja → Lista aktywnych po terminie na górze
- Nowe wypożyczenie → Kto wypożycza?
- Kto wypożycza? → Co wybór z magazynu lub skan QR (ktoś ode mnie)
- Kto wypożycza? → Co nazwa, zdjęcie, opcjonalnie do magazynu (ja od kogoś)
- Co nazwa, zdjęcie, opcjonalnie do magazynu → Od kogo / komu oddać osoba z kontaktów
- Komu osoba z kontaktów, mail, telefon → Termin i przypomnienia data zwrotu, jak często przypominać
- Od kogo / komu oddać osoba z kontaktów → Termin i przypomnienia data zwrotu, jak często przypominać
- Termin i przypomnienia data zwrotu, jak często przypominać → Stan przy wydaniu zdjęcie, notatka
- Stan przy wydaniu zdjęcie, notatka → Walidacja inputu data w przyszłości, rzecz dostępna
- Walidacja inputu data w przyszłości, rzecz dostępna → Zapis do tabeli loans kierunek: ode mnie / od kogoś
- Zapis do tabeli loans kierunek: ode mnie / od kogoś → Po zapisie status rzeczy, termin w kalendarzu, przypomnienia
- Zwrot → Wybór wypożyczenia lista aktywnych lub skan QR
- Wybór wypożyczenia lista aktywnych lub skan QR → Stan przy zwrocie zdjęcie, uwagi
- Stan przy zwrocie zdjęcie, uwagi → Zamknięcie rzecz wraca na miejsce, przypomnienia anulowane
- Przedłużenie terminu → Nowa data zwrotu przeliczenie przypomnień
- SZUKANIE RZECZY → Sposób szukania
- Sposób szukania → Wpisanie nazwy podpowiedzi przy pisaniu, literówki OK (nazwa)
- Sposób szukania → Skan QR lub EAN przedmiot albo pudełko (skan)
- Sposób szukania → Filtr kategoria, tag, lokalizacja (filtr)
- Wpisanie nazwy podpowiedzi przy pisaniu, literówki OK → Ile wyników?
- Skan QR lub EAN przedmiot albo pudełko → Ile wyników?
- Filtr kategoria, tag, lokalizacja → Ile wyników?
- Ile wyników? → Brak w magazynie (0)
- Ile wyników? → Karta przedmiotu (1)
- Ile wyników? → Lista wyników nazwa, lokalizacja, ilość (wiele)
- Lista wyników nazwa, lokalizacja, ilość → Karta przedmiotu
- Brak w magazynie → Było kiedyś?
- Było kiedyś? → Historia zużyte, wyrzucone, wypożyczone komu (tak)
- Było kiedyś? → Podpowiedzi podobne nazwy, dodaj do magazynu (nie)
- Karta przedmiotu → Lokalizacja Mieszkanie › Pokój › Szafa › Półka
- Lokalizacja Mieszkanie › Pokój › Szafa › Półka → Zdjęcia przedmiotu i miejsca
- Zdjęcia przedmiotu i miejsca → Status ilość, partie, wypożyczone komu
- Status ilość, partie, wypożyczone komu → Co dalej?
- Co dalej? → Tylko sprawdzenie zamknij, bez zmian
- Co dalej? → Zużyj / wydaj
- Co dalej? → Przenieś
- Co dalej? → Wypożycz
- Co dalej? → Nie ma tam popraw lokalizację
- USUWANIE Z MAGAZYNU → Wybór rzeczy skan, wyszukiwarka, lista
- Wybór rzeczy skan, wyszukiwarka, lista → Kilka partii?
- Kilka partii? → Wybór partii domyślnie najkrótsza data (tak)
- Kilka partii? → Ilość całość albo część (nie)
- Wybór partii domyślnie najkrótsza data → Ilość całość albo część
- Ilość całość albo część → Powód
- Powód → Zapis ruchu w historii przedmiot zostaje z ilością 0 (zużycie)
- Powód → Dlaczego przeterminowane, zepsute, inne (wyrzucenie)
- Powód → Komu i za ile opcjonalnie (sprzedaż / oddanie)
- Powód → Przejście do Wypożyczeń (wypożyczenie)
- Powód → Korekta nie liczy się do statystyk (pomyłka w danych)
- Dlaczego przeterminowane, zepsute, inne → Zapis ruchu w historii przedmiot zostaje z ilością 0
- Komu i za ile opcjonalnie → Zapis ruchu w historii przedmiot zostaje z ilością 0
- Korekta nie liczy się do statystyk → Zapis ruchu w historii przedmiot zostaje z ilością 0
- Zapis ruchu w historii przedmiot zostaje z ilością 0 → Ma dokumenty?
- Ma dokumenty? → Archiwum dokumentów paragon zostaje (tak)
- Ma dokumenty? → Poniżej minimum? (nie)
- Archiwum dokumentów paragon zostaje → Poniżej minimum?
- Poniżej minimum? → Dodać do listy zakupów? (tak)
- Poniżej minimum? → Koniec z opcją cofnij (nie)
- Dodać do listy zakupów? → Koniec z opcją cofnij
- RZECZY Z GWARANCJĄ → Co robisz?
- Co robisz? → Lista sortowana po końcu ochrony
- Lista sortowana po końcu ochrony → Status aktywna / kończy się / wygasła
- Co robisz? → Dodaj gwarancję do istniejącej rzeczy
- Dodaj gwarancję do istniejącej rzeczy → Dokumenty paragon, faktura PDF, nr seryjny
- Dokumenty paragon, faktura PDF, nr seryjny → Terminy gwarancja producenta, reklamacja w sklepie
- Terminy gwarancja producenta, reklamacja w sklepie → Przypomnienia np. 30 dni przed końcem
- Przypomnienia np. 30 dni przed końcem → Zapis
- Co robisz? → Zgłoś reklamację / naprawę
- Zgłoś reklamację / naprawę → Wybór rzeczy tylko z ważną ochroną
- Wybór rzeczy tylko z ważną ochroną → Opis zgłoszenia usterka, gdzie, data, nr zgłoszenia
- Opis zgłoszenia usterka, gdzie, data, nr zgłoszenia → Status
- Status → Zgłoszone przypomnienie gdy brak odpowiedzi
- Status → W naprawie
- Status → Naprawione / wymienione zaktualizuj terminy
- Status → Odrzucone notatka, dalsze kroki
- Co robisz? → Archiwum wygasłe i zakończone
- MAGAZYN MODUŁ → USUWANIE Z MAGAZYNU
- MAGAZYN MODUŁ → DODAWANIE DO MAGAZYNU
- MAGAZYN MODUŁ → WYPOŻYCZENIA
- MAGAZYN MODUŁ → SZUKANIE RZECZY
- MAGAZYN MODUŁ → RZECZY Z GWARANCJĄ

## Biblioteka
Aplikacja Django: `biblioteka`

### Elementy
- Polecanie znajdź rzecz dla kogoś
- Szukanie gier platforma, gatunek, czas ukończenia, single / co-op / multi
- Statystyki osobno dla każdej kategorii
- W trakcie godziny, % ukończenia
- BIBLIOTEKA
- Gry
- Dodawanie dane z IGDB, import biblioteki Steam
- Szczegóły platforma, gdzie posiadam, DLC
- Szukanie książek autor, gatunek, seria, liczba stron
- Dodawanie skan ISBN, ręcznie
- Książki i komiksy
- W trakcie strona, % postępu
- Filtry filmów gatunek, rok, długość, obsada, gdzie obejrzeć
- Szukanie przełącznik: film / serial / oba
- Zapis status, priorytet, kto polecił
- Filtry seriali gatunek, sezony, zakończony / trwa, gdzie obejrzeć
- Film dane z TMDB, długość, reżyser
- Filmy i seriale
- Film czy serial?
- Serial dane z TMDB, sezony, długość odcinka
- Postęp sezon, odcinek, nowe odcinki

### Przejścia
- BIBLIOTEKA → Książki i komiksy
- BIBLIOTEKA → Filmy i seriale
- BIBLIOTEKA → Gry
- BIBLIOTEKA → Polecanie znajdź rzecz dla kogoś
- BIBLIOTEKA → Statystyki osobno dla każdej kategorii
- Książki i komiksy → Dodawanie skan ISBN, ręcznie
- Książki i komiksy → W trakcie strona, % postępu
- Książki i komiksy → Szukanie książek autor, gatunek, seria, liczba stron
- Filmy i seriale → Film czy serial?
- Film czy serial? → Film dane z TMDB, długość, reżyser (film)
- Film czy serial? → Serial dane z TMDB, sezony, długość odcinka (serial)
- Serial dane z TMDB, sezony, długość odcinka → Postęp sezon, odcinek, nowe odcinki
- Filmy i seriale → Szukanie przełącznik: film / serial / oba
- Szukanie przełącznik: film / serial / oba → Filtry filmów gatunek, rok, długość, obsada, gdzie obejrzeć
- Szukanie przełącznik: film / serial / oba → Filtry seriali gatunek, sezony, zakończony / trwa, gdzie obejrzeć
- Gry → Dodawanie dane z IGDB, import biblioteki Steam
- Dodawanie dane z IGDB, import biblioteki Steam → Szczegóły platforma, gdzie posiadam, DLC
- Gry → W trakcie godziny, % ukończenia
- Gry → Szukanie gier platforma, gatunek, czas ukończenia, single / co-op / multi
- Dodawanie skan ISBN, ręcznie → Zapis status, priorytet, kto polecił
- Film dane z TMDB, długość, reżyser → Zapis status, priorytet, kto polecił
- Serial dane z TMDB, sezony, długość odcinka → Zapis status, priorytet, kto polecił
- Szczegóły platforma, gdzie posiadam, DLC → Zapis status, priorytet, kto polecił

## WIEDZA
Aplikacja Django: `wiedza`

### Elementy
- Wiedza z pracy incydent → runbook
- Gotowy?
- Wersja egzaminu aktualna?
- Egzamin próbny wynik per dział
- Wynik
- Alert materiały do nowej wersji
- Słabe zagadnienia fiszki i laby
- Ścieżki sieci, Linux, bezpieczeństwo, chmura, automatyzacja
- Samoocena 1–5 dla każdego zagadnienia
- Materiały i laby przypięte do zagadnień
- Sesje nauki bloki w kalendarzu
- Raport z egzaminu termin poprawki
- Zakres egzaminu lista zagadnień
- Certyfikat / kurs z katalogu
- Rejestracja egzaminu data w kalendarzu
- Odnowienie reguły dostawcy, przypomnienia
- Certyfikat ważność, link do odznaki
- Mapa umiejętności poziom 1–5, dowody
- PROGRAM NAUKI IT
- Platformy ćwiczeń CTF, wargames, laby
- Projekty i homelab VPS jako poligon

### Przejścia
- PROGRAM NAUKI IT → Ścieżki sieci, Linux, bezpieczeństwo, chmura, automatyzacja
- PROGRAM NAUKI IT → Projekty i homelab VPS jako poligon
- PROGRAM NAUKI IT → Platformy ćwiczeń CTF, wargames, laby
- PROGRAM NAUKI IT → Wiedza z pracy incydent → runbook
- PROGRAM NAUKI IT → Mapa umiejętności poziom 1–5, dowody
- Ścieżki sieci, Linux, bezpieczeństwo, chmura, automatyzacja → Certyfikat / kurs z katalogu
- Certyfikat / kurs z katalogu → Wersja egzaminu aktualna?
- Wersja egzaminu aktualna? → Alert materiały do nowej wersji (wycofywana wkrótce)
- Wersja egzaminu aktualna? → Zakres egzaminu lista zagadnień (tak)
- Alert materiały do nowej wersji → Zakres egzaminu lista zagadnień
- Zakres egzaminu lista zagadnień → Samoocena 1–5 dla każdego zagadnienia
- Samoocena 1–5 dla każdego zagadnienia → Materiały i laby przypięte do zagadnień
- Materiały i laby przypięte do zagadnień → Sesje nauki bloki w kalendarzu
- Sesje nauki bloki w kalendarzu → Egzamin próbny wynik per dział
- Egzamin próbny wynik per dział → Gotowy?
- Gotowy? → Słabe zagadnienia fiszki i laby (nie)
- Słabe zagadnienia fiszki i laby → Sesje nauki bloki w kalendarzu
- Gotowy? → Rejestracja egzaminu data w kalendarzu (tak)
- Rejestracja egzaminu data w kalendarzu → Wynik
- Wynik → Certyfikat ważność, link do odznaki (zdany)
- Wynik → Raport z egzaminu termin poprawki (niezdany)
- Raport z egzaminu termin poprawki → Słabe zagadnienia fiszki i laby
- Certyfikat ważność, link do odznaki → Odnowienie reguły dostawcy, przypomnienia
- Certyfikat ważność, link do odznaki → Mapa umiejętności poziom 1–5, dowody

## RZECZY DO ROBIENIA CO JAKIŚ OKRES
Aplikacja Django: `rzeczy_okresowe`

### Elementy
- Akcja
- Dziś i zaległe wszystkie kategorie
- Następny termin liczony według rodzaju
- Nowa data
- Pominięte zapis w historii
- Reguła np. 10. każdego miesiąca
- Odstęp np. 90 dni od ostatniego
- Rodzaj powtarzania
- Licznik np. co 15 000 km
- Kategoria zdrowie, dom, auto, dokumenty, finanse, IT, ludzie, zwierzęta
- Przypomnienia ile dni wcześniej, eskalacja
- Powiązania przedmiot, osoba, koszt, kalendarz
- Zapis
- Dodawanie
- Data wygaśnięcia
- Okno dat opcjonalnie warunek pogody
- Powiązanie z magazynem zużycie dzienne
- Zapas −1 mało? zakup lub recepta
- Potwierdzenie
- Dawka o godzinie powiadomienie bez nazwy leku
- Leki harmonogram, zapas, historia
- Ponowne przypomnienie
- RZECZY OKRESOWE
- Lista do odhaczania pakowanie z magazynu
- Szablony wyjazdy, wydarzenia
- Data wyjazdu lub wydarzenia
- Zadania względne X dni przed i po
- Nawyki cel tygodniowy, serie
- Koszty roczne podsumowanie

### Przejścia
- RZECZY OKRESOWE → Dziś i zaległe wszystkie kategorie
- RZECZY OKRESOWE → Dodawanie
- RZECZY OKRESOWE → Leki harmonogram, zapas, historia
- RZECZY OKRESOWE → Szablony wyjazdy, wydarzenia
- RZECZY OKRESOWE → Nawyki cel tygodniowy, serie
- RZECZY OKRESOWE → Koszty roczne podsumowanie
- Dodawanie → Kategoria zdrowie, dom, auto, dokumenty, finanse, IT, ludzie, zwierzęta
- Kategoria zdrowie, dom, auto, dokumenty, finanse, IT, ludzie, zwierzęta → Rodzaj powtarzania
- Rodzaj powtarzania → Reguła np. 10. każdego miesiąca (stały kalendarz)
- Rodzaj powtarzania → Odstęp np. 90 dni od ostatniego (od wykonania)
- Rodzaj powtarzania → Licznik np. co 15 000 km (licznik)
- Rodzaj powtarzania → Data wygaśnięcia (ważność)
- Rodzaj powtarzania → Okno dat opcjonalnie warunek pogody (sezon)
- Rodzaj powtarzania → Powiązanie z magazynem zużycie dzienne (zapas)
- Reguła np. 10. każdego miesiąca → Przypomnienia ile dni wcześniej, eskalacja
- Odstęp np. 90 dni od ostatniego → Przypomnienia ile dni wcześniej, eskalacja
- Licznik np. co 15 000 km → Przypomnienia ile dni wcześniej, eskalacja
- Data wygaśnięcia → Przypomnienia ile dni wcześniej, eskalacja
- Okno dat opcjonalnie warunek pogody → Przypomnienia ile dni wcześniej, eskalacja
- Powiązanie z magazynem zużycie dzienne → Przypomnienia ile dni wcześniej, eskalacja
- Przypomnienia ile dni wcześniej, eskalacja → Powiązania przedmiot, osoba, koszt, kalendarz
- Powiązania przedmiot, osoba, koszt, kalendarz → Zapis
- Dziś i zaległe wszystkie kategorie → Akcja
- Akcja → Następny termin liczony według rodzaju (zrobione)
- Akcja → Nowa data (przełóż)
- Akcja → Pominięte zapis w historii (pomiń)
- Pominięte zapis w historii → Następny termin liczony według rodzaju
- Leki harmonogram, zapas, historia → Dawka o godzinie powiadomienie bez nazwy leku
- Dawka o godzinie powiadomienie bez nazwy leku → Potwierdzenie
- Potwierdzenie → Zapas −1 mało? zakup lub recepta (przyjęte)
- Potwierdzenie → Ponowne przypomnienie (później)
- Potwierdzenie → Ponowne przypomnienie (brak reakcji)
- Szablony wyjazdy, wydarzenia → Data wyjazdu lub wydarzenia
- Data wyjazdu lub wydarzenia → Zadania względne X dni przed i po
- Zadania względne X dni przed i po → Lista do odhaczania pakowanie z magazynu

## Security
Aplikacja Django: `brak (zasady obowiązujące cały interfejs)`

### Elementy
- KLUCZE SHA 256
- SSH tylko kluczem · ed25519, odcisk SHA256, bez hasła i roota
- IAM GCP · minimalne uprawnienia
- Dostęp
- 2FA · konto Google i panel
- Firewall GCP · publicznie tylko 443
- SSH przez IAP / VPN · port 22 bez dostępu z internetu
- Sieć
- HTTPS · certyfikat z auto-odnawianiem
- Logowanie do panelu · sesje, limit prób
- Aplikacja
- Sekrety poza kodem · .env / Secret Manager
- Osobny token dla każdego agenta · tylko potrzebne uprawnienia, rotacja
- AGENCI
- Zakresy Google API · najwęższe możliwe, np. tylko odczyt
- SECURITY VPS
- Tokeny i API
- Klucze zewnętrznych API · TMDB, IGDB, Steam, Places
- Szyfrowanie wrażliwych pól · leki, najemcy, kontakty, finanse, dokumenty
- Dane wrażliwe
- Powiadomienia bez szczegółów · np. bez nazwy leku
- Dane innych osób · najemcy, rekruterzy, wypożyczający: · tylko potrzebne pola, usuwanie po czasie
- Zasada 3-2-1 · 3 kopie, 2 rodzaje nośników, 1 poza domem
- Kopie: PC + chmura + dysk offline · VPS po wysyłce trzyma tylko hashe
- Backupy
- Test odtwarzania · pełny i częściowy, regularnie
- Logi i alerty · powiadomienie na telefon
- Monitoring
- RZECZY OKRESOWE
- Aktualizacje · system i pakiety Python

### Przejścia
- SECURITY VPS → Dostęp
- SECURITY VPS → Sieć
- SECURITY VPS → Aplikacja
- SECURITY VPS → Tokeny i API
- SECURITY VPS → Dane wrażliwe
- SECURITY VPS → Backupy
- SECURITY VPS → Monitoring
- Dostęp → SSH tylko kluczem · ed25519, odcisk SHA256, bez hasła i roota
- Dostęp → IAM GCP · minimalne uprawnienia
- Dostęp → 2FA · konto Google i panel
- Sieć → Firewall GCP · publicznie tylko 443
- Sieć → SSH przez IAP / VPN · port 22 bez dostępu z internetu
- Aplikacja → HTTPS · certyfikat z auto-odnawianiem
- Aplikacja → Logowanie do panelu · sesje, limit prób
- Aplikacja → Sekrety poza kodem · .env / Secret Manager
- Tokeny i API → Osobny token dla każdego agenta · tylko potrzebne uprawnienia, rotacja
- Tokeny i API → Zakresy Google API · najwęższe możliwe, np. tylko odczyt
- Tokeny i API → Klucze zewnętrznych API · TMDB, IGDB, Steam, Places
- Dane wrażliwe → Szyfrowanie wrażliwych pól · leki, najemcy, kontakty, finanse, dokumenty
- Dane wrażliwe → Powiadomienia bez szczegółów · np. bez nazwy leku
- Dane wrażliwe → Dane innych osób · najemcy, rekruterzy, wypożyczający: · tylko potrzebne pola, usuwanie po czasie
- Backupy → Zasada 3-2-1 · 3 kopie, 2 rodzaje nośników, 1 poza domem
- Zasada 3-2-1 · 3 kopie, 2 rodzaje nośników, 1 poza domem → Kopie: PC + chmura + dysk offline · VPS po wysyłce trzyma tylko hashe
- Backupy → Test odtwarzania · pełny i częściowy, regularnie
- Test odtwarzania · pełny i częściowy, regularnie → RZECZY OKRESOWE
- Monitoring → Logi i alerty · powiadomienie na telefon
- Monitoring → Aktualizacje · system i pakiety Python
- Aktualizacje · system i pakiety Python → RZECZY OKRESOWE
- Osobny token dla każdego agenta · tylko potrzebne uprawnienia, rotacja → AGENCI

## NIERUCHOMOSC
Aplikacja Django: `nieruchomosc`

### Elementy
- Czynsz · kwota, dzień płatności, kaucja
- Wpłaty · zapłacone / zaległe
- Przypomnienie najemcy
- Umowa · od – do, protokół zdawczy
- RZECZY OKRESOWE
- Szukanie najemcy · ogłoszenie, oglądanie
- Najem · które mieszkanie, komu, za ile
- Usterki · zgłoszenia od najemcy
- Wynajęte?
- Najemca · kto, kontakt, od kiedy
- Moje mieszkania · adres, metraż, stan
- Skrypty: szukanie ofert · portale ogłoszeniowe, filtry, · alert o nowych ofertach
- Mieszkania na wynajem · zakup i najem
- Analiza opłacalności · cena, czynsz rynkowy, koszty, rentowność
- Zakup kolejnych
- Opłaca się?
- Dokumenty · umowa, ubezpieczenie, protokoły
- Odrzucone · powód
- Terminy · przeglądy, odczyty liczników, płatności
- MAGAZYN
- NIERUCHOMOŚĆ
- Obecne mieszkanie
- Wyposażenie
- Oględziny i sprawdzenie · stan, księga wieczysta, wspólnota
- Zakup · finansowanie, notariusz
- Zgłoszenie · opis, zdjęcie, data
- W naprawie · kto robi, koszt
- Usterki i remonty
- Zrobione
- FINANSE
- Koszty stałe · czynsz, media, internet
- Własny dom
- Skrypty: szukanie działki · ogłoszenia, przetargi, filtry, · alert o nowych ofertach
- Pasuje?
- Analiza działki · MPZP / WZ, media, dojazd, kształt, grunt
- Odrzucone · powód
- Protokół wokół domowy · przeprowadzka, media, ubezpieczenie, · zmiana adresu, przeglądy
- Plan domu · budżet, projekt, pozwolenia, harmonogram
- Budowa / zakup · etapy, wykonawcy, odbiory
- HOMEBASE

### Przejścia
- NIERUCHOMOŚĆ → Obecne mieszkanie
- NIERUCHOMOŚĆ → Mieszkania na wynajem · zakup i najem
- NIERUCHOMOŚĆ → Własny dom
- Obecne mieszkanie → Koszty stałe · czynsz, media, internet
- Obecne mieszkanie → Dokumenty · umowa, ubezpieczenie, protokoły
- Obecne mieszkanie → Usterki i remonty
- Obecne mieszkanie → Wyposażenie
- Obecne mieszkanie → Terminy · przeglądy, odczyty liczników, płatności
- Usterki i remonty → Zgłoszenie · opis, zdjęcie, data
- Zgłoszenie · opis, zdjęcie, data → W naprawie · kto robi, koszt
- W naprawie · kto robi, koszt → Zrobione
- Dokumenty · umowa, ubezpieczenie, protokoły → Terminy · przeglądy, odczyty liczników, płatności (koniec umowy / polisy)
- Mieszkania na wynajem · zakup i najem → Moje mieszkania · adres, metraż, stan
- Mieszkania na wynajem · zakup i najem → Zakup kolejnych
- Zakup kolejnych → Skrypty: szukanie ofert · portale ogłoszeniowe, filtry, · alert o nowych ofertach
- Skrypty: szukanie ofert · portale ogłoszeniowe, filtry, · alert o nowych ofertach → Analiza opłacalności · cena, czynsz rynkowy, koszty, rentowność
- Analiza opłacalności · cena, czynsz rynkowy, koszty, rentowność → Opłaca się?
- Opłaca się? → Odrzucone · powód (nie)
- Opłaca się? → Oględziny i sprawdzenie · stan, księga wieczysta, wspólnota (tak)
- Oględziny i sprawdzenie · stan, księga wieczysta, wspólnota → Zakup · finansowanie, notariusz
- Zakup · finansowanie, notariusz → Moje mieszkania · adres, metraż, stan (dopisz do listy)
- Moje mieszkania · adres, metraż, stan → Wynajęte?
- Wynajęte? → Szukanie najemcy · ogłoszenie, oglądanie (nie)
- Szukanie najemcy · ogłoszenie, oglądanie → Najem · które mieszkanie, komu, za ile
- Wynajęte? → Najem · które mieszkanie, komu, za ile (tak)
- Najem · które mieszkanie, komu, za ile → Najemca · kto, kontakt, od kiedy
- Najem · które mieszkanie, komu, za ile → Czynsz · kwota, dzień płatności, kaucja
- Najem · które mieszkanie, komu, za ile → Umowa · od – do, protokół zdawczy
- Najem · które mieszkanie, komu, za ile → Usterki · zgłoszenia od najemcy
- Czynsz · kwota, dzień płatności, kaucja → Wpłaty · zapłacone / zaległe
- Wpłaty · zapłacone / zaległe → Przypomnienie najemcy (zaległa)
- Własny dom → Skrypty: szukanie działki · ogłoszenia, przetargi, filtry, · alert o nowych ofertach
- Skrypty: szukanie działki · ogłoszenia, przetargi, filtry, · alert o nowych ofertach → Analiza działki · MPZP / WZ, media, dojazd, kształt, grunt
- Analiza działki · MPZP / WZ, media, dojazd, kształt, grunt → Pasuje?
- Pasuje? → Odrzucone · powód (nie)
- Pasuje? → Plan domu · budżet, projekt, pozwolenia, harmonogram (tak)
- Plan domu · budżet, projekt, pozwolenia, harmonogram → Budowa / zakup · etapy, wykonawcy, odbiory
- Budowa / zakup · etapy, wykonawcy, odbiory → Protokół wokół domowy · przeprowadzka, media, ubezpieczenie, · zmiana adresu, przeglądy
- Protokół wokół domowy · przeprowadzka, media, ubezpieczenie, · zmiana adresu, przeglądy → HOMEBASE (po przeprowadzce)
- Koszty stałe · czynsz, media, internet → FINANSE
- W naprawie · kto robi, koszt → FINANSE
- Analiza opłacalności · cena, czynsz rynkowy, koszty, rentowność → FINANSE
- Wpłaty · zapłacone / zaległe → FINANSE
- Plan domu · budżet, projekt, pozwolenia, harmonogram → FINANSE
- Wyposażenie → MAGAZYN
- Terminy · przeglądy, odczyty liczników, płatności → RZECZY OKRESOWE
- Umowa · od – do, protokół zdawczy → RZECZY OKRESOWE (koniec umowy)
- Czynsz · kwota, dzień płatności, kaucja → RZECZY OKRESOWE (termin płatności)

## Praca_i_planowanie
Aplikacja Django: `planowanie`

### Elementy
- Cele miesięczne
- Plan tygodnia
- Cele kwartalne
- Zadania · termin, czas, projekt
- KALENDARZ · bloki czasu, terminy rozmów
- Cele roczne
- Priorytet?
- Dziś
- Przegląd tygodnia · co zrobione, co przenieść
- Inbox · wszystko, co wpada
- Etapy rekrutacji · rozmowa HR, techniczna, · zadanie rekrutacyjne
- Planowanie
- Kiedyś / może
- Oferta?
- Negocjacje · wynagrodzenie, umowa, data startu
- Decyzja · przyjmuję / odrzucam
- PRACA
- PRACA I PLANOWANIE
- Usuń
- Odpowiedź?
- Dokumenty · CV PL / EN, portfolio, GitHub, LinkedIn
- Follow-up · przypomnienie po kilku dniach
- Cel zawodowy · stanowisko, branża, widełki, tryb pracy
- Kariera i szukanie pracy
- Dopasowanie CV · pod konkretną ofertę
- Aplikacja wysłana · data, link, kontakt, status
- Odmowa · notatka: czego zabrakło
- WIEDZA
- Aplikować?
- Inne źródła · polecenia, networking, wydarzenia, · staże, zlecenia freelance
- Ocena oferty · wymagania vs umiejętności, · widełki, lokalizacja, umowa
- Odrzucone · powód
- Skrypty: szukanie ofert · portale z ofertami IT, LinkedIn, · filtry, alert o nowych

### Przejścia
- PRACA I PLANOWANIE → Planowanie
- PRACA I PLANOWANIE → Kariera i szukanie pracy
- Planowanie → Cele roczne
- Cele roczne → Cele kwartalne
- Cele kwartalne → Cele miesięczne
- Cele miesięczne → Plan tygodnia
- Planowanie → Inbox · wszystko, co wpada
- Inbox · wszystko, co wpada → Priorytet?
- Priorytet? → Dziś (pilne i ważne)
- Priorytet? → Plan tygodnia (ważne)
- Priorytet? → Kiedyś / może (niepilne)
- Priorytet? → Usuń (nieważne)
- Plan tygodnia → Zadania · termin, czas, projekt
- Dziś → Zadania · termin, czas, projekt
- Zadania · termin, czas, projekt → KALENDARZ · bloki czasu, terminy rozmów
- Zadania · termin, czas, projekt → Przegląd tygodnia · co zrobione, co przenieść
- Przegląd tygodnia · co zrobione, co przenieść → Plan tygodnia (korekta)
- Kariera i szukanie pracy → Cel zawodowy · stanowisko, branża, widełki, tryb pracy
- Cel zawodowy · stanowisko, branża, widełki, tryb pracy → Cele roczne (cel na rok)
- Kariera i szukanie pracy → Dokumenty · CV PL / EN, portfolio, GitHub, LinkedIn
- Kariera i szukanie pracy → Skrypty: szukanie ofert · portale z ofertami IT, LinkedIn, · filtry, alert o nowych
- Kariera i szukanie pracy → Inne źródła · polecenia, networking, wydarzenia, · staże, zlecenia freelance
- Skrypty: szukanie ofert · portale z ofertami IT, LinkedIn, · filtry, alert o nowych → Ocena oferty · wymagania vs umiejętności, · widełki, lokalizacja, umowa
- Inne źródła · polecenia, networking, wydarzenia, · staże, zlecenia freelance → Ocena oferty · wymagania vs umiejętności, · widełki, lokalizacja, umowa
- Ocena oferty · wymagania vs umiejętności, · widełki, lokalizacja, umowa → Aplikować?
- Aplikować? → Odrzucone · powód (nie)
- Aplikować? → Dopasowanie CV · pod konkretną ofertę (tak)
- Dokumenty · CV PL / EN, portfolio, GitHub, LinkedIn → Dopasowanie CV · pod konkretną ofertę
- Dopasowanie CV · pod konkretną ofertę → Aplikacja wysłana · data, link, kontakt, status
- Aplikacja wysłana · data, link, kontakt, status → Odpowiedź?
- Odpowiedź? → Follow-up · przypomnienie po kilku dniach (brak)
- Follow-up · przypomnienie po kilku dniach → Odpowiedź?
- Odpowiedź? → Etapy rekrutacji · rozmowa HR, techniczna, · zadanie rekrutacyjne (zaproszenie)
- Odpowiedź? → Odmowa · notatka: czego zabrakło (odmowa)
- Etapy rekrutacji · rozmowa HR, techniczna, · zadanie rekrutacyjne → Oferta?
- Oferta? → Odmowa · notatka: czego zabrakło (nie)
- Oferta? → Negocjacje · wynagrodzenie, umowa, data startu (tak)
- Negocjacje · wynagrodzenie, umowa, data startu → Decyzja · przyjmuję / odrzucam
- Etapy rekrutacji · rozmowa HR, techniczna, · zadanie rekrutacyjne → KALENDARZ · bloki czasu, terminy rozmów (terminy rozmów)
- Odmowa · notatka: czego zabrakło → WIEDZA (braki do nadrobienia)
- Decyzja · przyjmuję / odrzucam → PRACA (nowa praca)

## AGENCI
Aplikacja Django: `wspolne (strona statusu agentów)`

### Elementy
- Druga kopia offline · dysk zewnętrzny, zasada 3-2-1
- Kopia w chmurze potwierdzona?
- RZECZY OKRESOWE
- Chmura · jedyna pełna kopia plików na VPS-ie
- Rejestr hashy na VPS · SHA-256, nazwa, gdzie leży w chmurze, data
- Okresowa kontrola chmury · czy każdy hash z rejestru · ma zgodny plik w chmurze
- Alert · przywróć z komputera
- Usuń pliki z VPS
- Ponów wysyłkę · pliki zostają na VPS
- Wysyłka na chmurę · planowany · z VPS, tylko nowe (te same hashe), · szyfrowanie, wersje
- BAZA DANYCH
- SECURITY
- Agent: Biblioteka · planowany, TMDB, IGDB, Steam
- Własny interfejs WWW · hostowany na VPS
- Inne źródła przypomnień · najem, follow-up z rekrutacji, · kombucza, kontrola chmury
- Taki sam jak na VPS?
- Porównanie list hashy · których hashy brakuje na VPS
- Wysyłka tylko nowych i zmienionych · HTTPS + token, kolejka offline
- VPS NA GCP · Python
- Agent: Rzeczy okresowe · planowany
- Agent: Przypomnienia · planowany
- Aplikacja na telefon · powiadomienia
- Agent: Wiedza · planowany
- Nic nie wysyłaj
- Legenda · zielony: działa · żółty: w budowie · szary: planowany
- Agent: Kalendarz · w budowie, zmiany przez syncToken
- SHA-256 każdego przepisu · z treści (nazwa + składniki + kroki), · nie tylko z nazwy
- Komputer (PC) · przepisy i inne lokalne dane
- Ten sam schemat · Magazyn, Biblioteka, Wiedza, Elektronika · (Kalendarz: syncToken z Google)
- Agent przepisów · planowany
- Jeden klucz całej listy · SHA-256 z posortowanych hashy
- Agent: Magazyn · planowany, Gmail API (tylko odczyt), OCR paragonów
- JEDZENIE

### Przejścia
- VPS NA GCP · Python → Własny interfejs WWW · hostowany na VPS
- VPS NA GCP · Python → BAZA DANYCH
- VPS NA GCP · Python → Agent: Kalendarz · w budowie, zmiany przez syncToken
- VPS NA GCP · Python → Agent: Magazyn · planowany, Gmail API (tylko odczyt), OCR paragonów
- VPS NA GCP · Python → Agent: Biblioteka · planowany, TMDB, IGDB, Steam
- VPS NA GCP · Python → Agent: Wiedza · planowany
- VPS NA GCP · Python → Agent: Rzeczy okresowe · planowany
- Agent: Kalendarz · w budowie, zmiany przez syncToken → Agent: Przypomnienia · planowany
- Agent: Magazyn · planowany, Gmail API (tylko odczyt), OCR paragonów → Agent: Przypomnienia · planowany
- Agent: Rzeczy okresowe · planowany → Agent: Przypomnienia · planowany
- Agent: Biblioteka · planowany, TMDB, IGDB, Steam → Agent: Przypomnienia · planowany (nowe odcinki)
- Agent: Wiedza · planowany → Agent: Przypomnienia · planowany (sesje, egzaminy)
- Inne źródła przypomnień · najem, follow-up z rekrutacji, · kombucza, kontrola chmury → Agent: Przypomnienia · planowany
- Agent: Przypomnienia · planowany → Aplikacja na telefon · powiadomienia
- Komputer (PC) · przepisy i inne lokalne dane → Agent przepisów · planowany
- Agent przepisów · planowany → SHA-256 każdego przepisu · z treści (nazwa + składniki + kroki), · nie tylko z nazwy
- SHA-256 każdego przepisu · z treści (nazwa + składniki + kroki), · nie tylko z nazwy → Jeden klucz całej listy · SHA-256 z posortowanych hashy
- Jeden klucz całej listy · SHA-256 z posortowanych hashy → Taki sam jak na VPS?
- Taki sam jak na VPS? → Nic nie wysyłaj (tak)
- Taki sam jak na VPS? → Porównanie list hashy · których hashy brakuje na VPS (nie)
- Porównanie list hashy · których hashy brakuje na VPS → Wysyłka tylko nowych i zmienionych · HTTPS + token, kolejka offline
- Wysyłka tylko nowych i zmienionych · HTTPS + token, kolejka offline → VPS NA GCP · Python
- Agent przepisów · planowany → JEDZENIE
- Jeden klucz całej listy · SHA-256 z posortowanych hashy → Ten sam schemat · Magazyn, Biblioteka, Wiedza, Elektronika · (Kalendarz: syncToken z Google)
- BAZA DANYCH → Wysyłka na chmurę · planowany · z VPS, tylko nowe (te same hashe), · szyfrowanie, wersje
- Wysyłka na chmurę · planowany · z VPS, tylko nowe (te same hashe), · szyfrowanie, wersje → Chmura · jedyna pełna kopia plików na VPS-ie
- Chmura · jedyna pełna kopia plików na VPS-ie → Kopia w chmurze potwierdzona?
- Kopia w chmurze potwierdzona? → Ponów wysyłkę · pliki zostają na VPS (nie)
- Ponów wysyłkę · pliki zostają na VPS → Wysyłka na chmurę · planowany · z VPS, tylko nowe (te same hashe), · szyfrowanie, wersje
- Kopia w chmurze potwierdzona? → Usuń pliki z VPS (tak)
- Chmura · jedyna pełna kopia plików na VPS-ie → Druga kopia offline · dysk zewnętrzny, zasada 3-2-1
- Usuń pliki z VPS → Rejestr hashy na VPS · SHA-256, nazwa, gdzie leży w chmurze, data
- Rejestr hashy na VPS · SHA-256, nazwa, gdzie leży w chmurze, data → Taki sam jak na VPS? (porównanie)
- Rejestr hashy na VPS · SHA-256, nazwa, gdzie leży w chmurze, data → Okresowa kontrola chmury · czy każdy hash z rejestru · ma zgodny plik w chmurze
- Okresowa kontrola chmury · czy każdy hash z rejestru · ma zgodny plik w chmurze → Alert · przywróć z komputera (brak / niezgodny)
- Alert · przywróć z komputera → Agent: Przypomnienia · planowany
- Okresowa kontrola chmury · czy każdy hash z rejestru · ma zgodny plik w chmurze → RZECZY OKRESOWE (harmonogram)
- Wysyłka na chmurę · planowany · z VPS, tylko nowe (te same hashe), · szyfrowanie, wersje → SECURITY (zasady backupu)

## PRACA
Aplikacja Django: `praca`

### Elementy
- Sieć
- Security i backupy
- Wsparcie użytkowników · zgłoszenia
- Runbooki · incydent → instrukcja
- R2M · administracja IT
- Zarządzanie dostępami · konta, uprawnienia
- WIEDZA
- Sprzęt · zakup i konfiguracja
- Moje minimum · koszty życia, obecne zarobki
- FINANSE
- Systemy i oprogramowanie · instalacja, aktualizacje
- PRACA
- Rozwój zawodowy
- Certyfikaty i kursy
- Forma umowy · UoP / B2B / zlecenie: porównanie na rękę
- Ile podać w rekrutacji · kwota startowa do negocjacji
- Kwota docelowa · brutto i netto na rękę
- W jaką ofertę celować
- Szukanie pracy
- PRACA I PLANOWANIE
- Poza pensją · benefity, tryb pracy, dojazd, rozwój
- Wysłane CV · która wersja, plik, list motywacyjny
- Wersje CV · plik, data, pod jaki typ stanowiska
- Widełki rynkowe · raporty płacowe, · widełki z zebranych ogłoszeń
- Pieniądze w tej ofercie · widełki z ogłoszenia, kwota, którą podałem
- Zapisane aplikacje · jedna karta na każdą aplikację
- Kopia ogłoszenia · treść, link, zrzut strony · (ogłoszenia znikają)
- Firma i kontakt · rekruter, mail, telefon
- Status i historia · daty etapów, notatki z rozmów

### Przejścia
- PRACA → R2M · administracja IT
- PRACA → Rozwój zawodowy
- PRACA → Szukanie pracy
- R2M · administracja IT → Sprzęt · zakup i konfiguracja
- R2M · administracja IT → Systemy i oprogramowanie · instalacja, aktualizacje
- R2M · administracja IT → Sieć
- R2M · administracja IT → Security i backupy
- R2M · administracja IT → Wsparcie użytkowników · zgłoszenia
- R2M · administracja IT → Zarządzanie dostępami · konta, uprawnienia
- Wsparcie użytkowników · zgłoszenia → Runbooki · incydent → instrukcja
- Rozwój zawodowy → Certyfikaty i kursy
- Runbooki · incydent → instrukcja → WIEDZA
- Certyfikaty i kursy → WIEDZA
- Szukanie pracy → Wersje CV · plik, data, pod jaki typ stanowiska
- Szukanie pracy → Zapisane aplikacje · jedna karta na każdą aplikację
- Szukanie pracy → W jaką ofertę celować
- Szukanie pracy → PRACA I PLANOWANIE (szukanie ofert i rekrutacja)
- Zapisane aplikacje · jedna karta na każdą aplikację → Wysłane CV · która wersja, plik, list motywacyjny
- Wersje CV · plik, data, pod jaki typ stanowiska → Wysłane CV · która wersja, plik, list motywacyjny
- Zapisane aplikacje · jedna karta na każdą aplikację → Kopia ogłoszenia · treść, link, zrzut strony · (ogłoszenia znikają)
- Zapisane aplikacje · jedna karta na każdą aplikację → Firma i kontakt · rekruter, mail, telefon
- Zapisane aplikacje · jedna karta na każdą aplikację → Status i historia · daty etapów, notatki z rozmów
- Zapisane aplikacje · jedna karta na każdą aplikację → Pieniądze w tej ofercie · widełki z ogłoszenia, kwota, którą podałem
- W jaką ofertę celować → Widełki rynkowe · raporty płacowe, · widełki z zebranych ogłoszeń
- Pieniądze w tej ofercie · widełki z ogłoszenia, kwota, którą podałem → Widełki rynkowe · raporty płacowe, · widełki z zebranych ogłoszeń (zbiór widełek)
- W jaką ofertę celować → Moje minimum · koszty życia, obecne zarobki
- W jaką ofertę celować → Forma umowy · UoP / B2B / zlecenie: porównanie na rękę
- W jaką ofertę celować → Poza pensją · benefity, tryb pracy, dojazd, rozwój
- Widełki rynkowe · raporty płacowe, · widełki z zebranych ogłoszeń → Kwota docelowa · brutto i netto na rękę
- Moje minimum · koszty życia, obecne zarobki → Kwota docelowa · brutto i netto na rękę
- Forma umowy · UoP / B2B / zlecenie: porównanie na rękę → Kwota docelowa · brutto i netto na rękę
- Kwota docelowa · brutto i netto na rękę → Ile podać w rekrutacji · kwota startowa do negocjacji
- Ile podać w rekrutacji · kwota startowa do negocjacji → Pieniądze w tej ofercie · widełki z ogłoszenia, kwota, którą podałem (podaję w aplikacji)
- Moje minimum · koszty życia, obecne zarobki → FINANSE

## Projekty
Aplikacja Django: `projekty`

### Elementy
- Dziennik partii · daty, pH, temperatura, smak
- Za kwaśna · rozcieńcz świeżą herbatą
- MAGAZYN
- Sprawdzenie składników i sprzętu · herbata, cukier, SCOBY, płyn startowy, · szklany słoik, gaza, pH-metr / paski, · butelki na ciśnienie
- pH od 2,5 do 4,2?
- Rozlanie · zwykle dzień 7–10, najpóźniej 14, · ok. 2,5 cm wolnego miejsca w butelce
- Druga fermentacja · opcjonalnie, 1–3 dni w temp. pokojowej
- Kombucza · cykl ok. 1–2 tygodni, powtarzalny
- Smak OK?
- Lodówka · ok. 4 °C, do 30 dni
- PROJEKTY
- Pleśń lub dziwny zapach?
- Dokup brakujące
- Wszystko jest?
- Odłóż SCOBY · z ok. 20% kombuczy, pod gazą, · do 30 dni
- Kolejna porcja
- Fermentuj dalej · pomiar co 1–2 dni
- Nastawienie · dzień 0, herbata zaparzona wrzątkiem, · ostudzona, płyn startowy pH ≤ 4,0, · przykryte gazą, ok. 20–25 °C
- RZECZY OKRESOWE
- Mycie i wyparzanie · słoik, łyżki, lejek, butelki
- Kontrola od dnia 7 · pH, zapach, wygląd, smak
- KALENDARZ
- Wylej płyn i SCOBY · wyparz słoik, zacznij od nowa

### Przejścia
- PROJEKTY → Kombucza · cykl ok. 1–2 tygodni, powtarzalny
- Kombucza · cykl ok. 1–2 tygodni, powtarzalny → Sprawdzenie składników i sprzętu · herbata, cukier, SCOBY, płyn startowy, · szklany słoik, gaza, pH-metr / paski, · butelki na ciśnienie
- Sprawdzenie składników i sprzętu · herbata, cukier, SCOBY, płyn startowy, · szklany słoik, gaza, pH-metr / paski, · butelki na ciśnienie → Wszystko jest?
- Wszystko jest? → Dokup brakujące (nie)
- Dokup brakujące → Sprawdzenie składników i sprzętu · herbata, cukier, SCOBY, płyn startowy, · szklany słoik, gaza, pH-metr / paski, · butelki na ciśnienie
- Wszystko jest? → Mycie i wyparzanie · słoik, łyżki, lejek, butelki (tak)
- Mycie i wyparzanie · słoik, łyżki, lejek, butelki → Nastawienie · dzień 0, herbata zaparzona wrzątkiem, · ostudzona, płyn startowy pH ≤ 4,0, · przykryte gazą, ok. 20–25 °C
- Nastawienie · dzień 0, herbata zaparzona wrzątkiem, · ostudzona, płyn startowy pH ≤ 4,0, · przykryte gazą, ok. 20–25 °C → Kontrola od dnia 7 · pH, zapach, wygląd, smak
- Kontrola od dnia 7 · pH, zapach, wygląd, smak → Pleśń lub dziwny zapach?
- Pleśń lub dziwny zapach? → Wylej płyn i SCOBY · wyparz słoik, zacznij od nowa (tak)
- Wylej płyn i SCOBY · wyparz słoik, zacznij od nowa → Sprawdzenie składników i sprzętu · herbata, cukier, SCOBY, płyn startowy, · szklany słoik, gaza, pH-metr / paski, · butelki na ciśnienie (od nowa)
- Pleśń lub dziwny zapach? → pH od 2,5 do 4,2? (nie)
- pH od 2,5 do 4,2? → Fermentuj dalej · pomiar co 1–2 dni (powyżej 4,2)
- Fermentuj dalej · pomiar co 1–2 dni → Kontrola od dnia 7 · pH, zapach, wygląd, smak (kolejny pomiar)
- pH od 2,5 do 4,2? → Za kwaśna · rozcieńcz świeżą herbatą (poniżej 2,5)
- pH od 2,5 do 4,2? → Smak OK? (tak)
- Smak OK? → Fermentuj dalej · pomiar co 1–2 dni (za słodka)
- Smak OK? → Rozlanie · zwykle dzień 7–10, najpóźniej 14, · ok. 2,5 cm wolnego miejsca w butelce (tak)
- Za kwaśna · rozcieńcz świeżą herbatą → Rozlanie · zwykle dzień 7–10, najpóźniej 14, · ok. 2,5 cm wolnego miejsca w butelce
- Rozlanie · zwykle dzień 7–10, najpóźniej 14, · ok. 2,5 cm wolnego miejsca w butelce → Druga fermentacja · opcjonalnie, 1–3 dni w temp. pokojowej
- Druga fermentacja · opcjonalnie, 1–3 dni w temp. pokojowej → Lodówka · ok. 4 °C, do 30 dni
- Rozlanie · zwykle dzień 7–10, najpóźniej 14, · ok. 2,5 cm wolnego miejsca w butelce → Odłóż SCOBY · z ok. 20% kombuczy, pod gazą, · do 30 dni
- Rozlanie · zwykle dzień 7–10, najpóźniej 14, · ok. 2,5 cm wolnego miejsca w butelce → Dziennik partii · daty, pH, temperatura, smak
- Odłóż SCOBY · z ok. 20% kombuczy, pod gazą, · do 30 dni → Kolejna porcja
- Kolejna porcja → Sprawdzenie składników i sprzętu · herbata, cukier, SCOBY, płyn startowy, · szklany słoik, gaza, pH-metr / paski, · butelki na ciśnienie (nowy cykl)
- Sprawdzenie składników i sprzętu · herbata, cukier, SCOBY, płyn startowy, · szklany słoik, gaza, pH-metr / paski, · butelki na ciśnienie → MAGAZYN (stan składników)
- Nastawienie · dzień 0, herbata zaparzona wrzątkiem, · ostudzona, płyn startowy pH ≤ 4,0, · przykryte gazą, ok. 20–25 °C → KALENDARZ (przypomnienie: pomiar od dnia 7)
- Kolejna porcja → RZECZY OKRESOWE (cykl co 1–2 tygodnie)

## Wycieczki
Aplikacja Django: `wycieczki`

### Elementy
- KALENDARZ · wydarzenie kilkudniowe
- Ocena starsza niż 2–3 lata?
- Termin
- Budżet
- FINANSE
- Rozliczenie · faktyczne koszty
- Po wyjeździe · zdjęcia, notatki
- Miejsce nadal działa?
- Pakowanie · checklista z szablonu
- Wyjazd
- Użyj w planie
- Do sprawdzenia · mogła się zmienić kuchnia lub właściciel
- Pomysł · gdzie, z kim
- WYCIECZKI
- Planowanie
- Restauracja czy miejsce?
- Plan dnia · atrakcje, godziny
- Przed kolejnym wyjazdem · filtr: miasto, ocena, wróciłbym, data oceny
- Ocena na bieżąco · tego samego dnia, po każdej wizycie
- Kryteria restauracji · jedzenie, obsługa, wnętrze, · cena do jakości
- Transport · bilety, dojazd
- Karta oceny · skala 1–10, każda liczba z opisem, · pytanie: wróciłbym? tak / może / nie
- Kontekst · data, sezon, z kim, co zamówione, · ile zapłacone, zdjęcie, Google Place ID
- Baza ocen · każda wizyta osobno, bez nadpisywania
- Kalibracja raz w roku · porównanie z miejscami wzorcowymi
- Oznacz jako zamknięte
- Kryteria miejsca · atrakcyjność, tłok, dojazd, · cena, ile czasu zajmuje
- Nocleg · rezerwacja, adres
- BAZA DANYCH
- RZECZY OKRESOWE · szablony wyjazdów, kalibracja

### Przejścia
- WYCIECZKI → Pomysł · gdzie, z kim
- Pomysł · gdzie, z kim → Planowanie
- Planowanie → Termin
- Planowanie → Budżet
- Planowanie → Transport · bilety, dojazd
- Planowanie → Nocleg · rezerwacja, adres
- Planowanie → Plan dnia · atrakcje, godziny
- Planowanie → Pakowanie · checklista z szablonu
- Pakowanie · checklista z szablonu → Wyjazd
- Wyjazd → Ocena na bieżąco · tego samego dnia, po każdej wizycie
- Ocena na bieżąco · tego samego dnia, po każdej wizycie → Restauracja czy miejsce?
- Restauracja czy miejsce? → Kryteria restauracji · jedzenie, obsługa, wnętrze, · cena do jakości (restauracja)
- Restauracja czy miejsce? → Kryteria miejsca · atrakcyjność, tłok, dojazd, · cena, ile czasu zajmuje (miejsce)
- Kryteria restauracji · jedzenie, obsługa, wnętrze, · cena do jakości → Karta oceny · skala 1–10, każda liczba z opisem, · pytanie: wróciłbym? tak / może / nie
- Kryteria miejsca · atrakcyjność, tłok, dojazd, · cena, ile czasu zajmuje → Karta oceny · skala 1–10, każda liczba z opisem, · pytanie: wróciłbym? tak / może / nie
- Karta oceny · skala 1–10, każda liczba z opisem, · pytanie: wróciłbym? tak / może / nie → Kontekst · data, sezon, z kim, co zamówione, · ile zapłacone, zdjęcie, Google Place ID
- Kontekst · data, sezon, z kim, co zamówione, · ile zapłacone, zdjęcie, Google Place ID → Baza ocen · każda wizyta osobno, bez nadpisywania
- Baza ocen · każda wizyta osobno, bez nadpisywania → Kalibracja raz w roku · porównanie z miejscami wzorcowymi
- Baza ocen · każda wizyta osobno, bez nadpisywania → Przed kolejnym wyjazdem · filtr: miasto, ocena, wróciłbym, data oceny
- Przed kolejnym wyjazdem · filtr: miasto, ocena, wróciłbym, data oceny → Miejsce nadal działa?
- Miejsce nadal działa? → Oznacz jako zamknięte (nie)
- Miejsce nadal działa? → Ocena starsza niż 2–3 lata? (tak)
- Ocena starsza niż 2–3 lata? → Do sprawdzenia · mogła się zmienić kuchnia lub właściciel (tak)
- Ocena starsza niż 2–3 lata? → Użyj w planie (nie)
- Do sprawdzenia · mogła się zmienić kuchnia lub właściciel → Użyj w planie
- Użyj w planie → Plan dnia · atrakcje, godziny (do planu dnia)
- Wyjazd → Po wyjeździe · zdjęcia, notatki
- Po wyjeździe · zdjęcia, notatki → Rozliczenie · faktyczne koszty
- Termin → KALENDARZ · wydarzenie kilkudniowe
- Budżet → FINANSE
- Rozliczenie · faktyczne koszty → FINANSE
- Pakowanie · checklista z szablonu → RZECZY OKRESOWE · szablony wyjazdów, kalibracja
- Kalibracja raz w roku · porównanie z miejscami wzorcowymi → RZECZY OKRESOWE · szablony wyjazdów, kalibracja
- Baza ocen · każda wizyta osobno, bez nadpisywania → BAZA DANYCH

## JEDZENIE
Aplikacja Django: `jedzenie`

### Elementy
- Da się trafić dokładnie?
- AGENCI · agent przepisów
- Zmiana gramatury wybranych · np. więcej kurczaka = więcej białka
- Co przeliczać?
- Podgląd na żywo · nowe gramatury i makro
- Skąd makro?
- Wpisanie wartości · pole liczbowe przy każdym suwaku
- Zapis wersji przepisu · oryginał zostaje bez zmian
- Plan posiłków · na tydzień
- Alert · zużyj najpierw
- Najbliższy wynik · z ostrzeżeniem, o ile różni się makro
- Skalowanie porcji · wszystkie składniki proporcjonalnie
- Kończy się termin?
- Dodawanie przepisu · nazwa, składniki z gramaturą, · kroki, liczba porcji
- FINANSE
- Makro przepisu · kcal, białko, tłuszcz, węglowodany · na porcję i na całość
- Lista zakupów · wspólna z MAGAZYNEM
- Zakupy
- Zmiana makro
- Suwaki · kcal, białko, tłuszcz, węglowodany
- Tabela wartości składników · kcal, B, T, W na 100 g
- Moduł przepisów
- Stan spiżarni i lodówki · lokalizacje i partie w MAGAZYNIE
- JEDZENIE
- MAGAZYN

### Przejścia
- JEDZENIE → Moduł przepisów
- JEDZENIE → Stan spiżarni i lodówki · lokalizacje i partie w MAGAZYNIE
- Moduł przepisów → Dodawanie przepisu · nazwa, składniki z gramaturą, · kroki, liczba porcji
- Dodawanie przepisu · nazwa, składniki z gramaturą, · kroki, liczba porcji → Skąd makro?
- Skąd makro? → Tabela wartości składników · kcal, B, T, W na 100 g (ze składników)
- Tabela wartości składników · kcal, B, T, W na 100 g → Makro przepisu · kcal, białko, tłuszcz, węglowodany · na porcję i na całość
- Skąd makro? → Makro przepisu · kcal, białko, tłuszcz, węglowodany · na porcję i na całość (wpisane ręcznie)
- Makro przepisu · kcal, białko, tłuszcz, węglowodany · na porcję i na całość → Zmiana makro
- Zmiana makro → Suwaki · kcal, białko, tłuszcz, węglowodany
- Zmiana makro → Wpisanie wartości · pole liczbowe przy każdym suwaku
- Suwaki · kcal, białko, tłuszcz, węglowodany → Wpisanie wartości · pole liczbowe przy każdym suwaku (ta sama wartość)
- Suwaki · kcal, białko, tłuszcz, węglowodany → Co przeliczać?
- Wpisanie wartości · pole liczbowe przy każdym suwaku → Co przeliczać?
- Co przeliczać? → Skalowanie porcji · wszystkie składniki proporcjonalnie (całą porcję)
- Co przeliczać? → Zmiana gramatury wybranych · np. więcej kurczaka = więcej białka (wybrane składniki)
- Skalowanie porcji · wszystkie składniki proporcjonalnie → Podgląd na żywo · nowe gramatury i makro
- Zmiana gramatury wybranych · np. więcej kurczaka = więcej białka → Podgląd na żywo · nowe gramatury i makro
- Podgląd na żywo · nowe gramatury i makro → Da się trafić dokładnie?
- Da się trafić dokładnie? → Najbliższy wynik · z ostrzeżeniem, o ile różni się makro (nie)
- Da się trafić dokładnie? → Zapis wersji przepisu · oryginał zostaje bez zmian (tak)
- Najbliższy wynik · z ostrzeżeniem, o ile różni się makro → Zapis wersji przepisu · oryginał zostaje bez zmian
- Zapis wersji przepisu · oryginał zostaje bez zmian → Plan posiłków · na tydzień
- Plan posiłków · na tydzień → Lista zakupów · wspólna z MAGAZYNEM
- Stan spiżarni i lodówki · lokalizacje i partie w MAGAZYNIE → Lista zakupów · wspólna z MAGAZYNEM
- Lista zakupów · wspólna z MAGAZYNEM → Zakupy
- Zakupy → Stan spiżarni i lodówki · lokalizacje i partie w MAGAZYNIE (nowa partia)
- Stan spiżarni i lodówki · lokalizacje i partie w MAGAZYNIE → Kończy się termin?
- Kończy się termin? → Alert · zużyj najpierw (tak)
- Alert · zużyj najpierw → Plan posiłków · na tydzień
- Zapis wersji przepisu · oryginał zostaje bez zmian → AGENCI · agent przepisów (synchronizacja SHA-256)
- Zakupy → FINANSE
- Stan spiżarni i lodówki · lokalizacje i partie w MAGAZYNIE → MAGAZYN

## HomeBase
Aplikacja Django: `homebase`

### Elementy
- Lokalizacja bazowa · adres, strefa czasowa, · domyślne miejsce wydarzeń
- KALENDARZ
- Dashboard · dziś w domu
- JEDZENIE
- Inne miejsca pobytu · praca, uczelnia, wyjazdy
- WYCIECZKI
- Obowiązki domowe · sprzątanie, pranie, śmieci
- RZECZY OKRESOWE
- HOMEBASE
- Sieć domowa · router, Wi-Fi, NAS
- SECURITY
- Urządzenia smart
- ELEKTRONIKA
- Kontakty · serwis, administracja
- Pokoje i schowki · struktura dom › pokój › szafa › półka
- MAGAZYN

### Przejścia
- HOMEBASE → Lokalizacja bazowa · adres, strefa czasowa, · domyślne miejsce wydarzeń
- HOMEBASE → Inne miejsca pobytu · praca, uczelnia, wyjazdy
- HOMEBASE → Dashboard · dziś w domu
- HOMEBASE → Obowiązki domowe · sprzątanie, pranie, śmieci
- HOMEBASE → Sieć domowa · router, Wi-Fi, NAS
- HOMEBASE → Urządzenia smart
- HOMEBASE → Kontakty · serwis, administracja
- Lokalizacja bazowa · adres, strefa czasowa, · domyślne miejsce wydarzeń → KALENDARZ
- Dashboard · dziś w domu → KALENDARZ
- Inne miejsca pobytu · praca, uczelnia, wyjazdy → WYCIECZKI
- Dashboard · dziś w domu → JEDZENIE
- Obowiązki domowe · sprzątanie, pranie, śmieci → RZECZY OKRESOWE
- Sieć domowa · router, Wi-Fi, NAS → SECURITY
- Urządzenia smart → ELEKTRONIKA
- HOMEBASE → Pokoje i schowki · struktura dom › pokój › szafa › półka
- Pokoje i schowki · struktura dom › pokój › szafa › półka → MAGAZYN (lokalizacje)

## Elektronika
Aplikacja Django: `elektronika`

### Elementy
- MAGAZYN · rzeczy z gwarancją
- Sprzęt · komputery, telefon, sieć, peryferia
- Karta urządzenia · model, nr seryjny, specyfikacja, konfiguracja
- Serwis i konserwacja · czyszczenie, bateria, aktualizacje firmware
- RZECZY OKRESOWE
- ELEKTRONIKA
- Projekty DIY
- PROJEKTY
- Do kupienia · wishlist, porównanie cen
- FINANSE

### Przejścia
- ELEKTRONIKA → Sprzęt · komputery, telefon, sieć, peryferia
- ELEKTRONIKA → Projekty DIY
- ELEKTRONIKA → Do kupienia · wishlist, porównanie cen
- Sprzęt · komputery, telefon, sieć, peryferia → Karta urządzenia · model, nr seryjny, specyfikacja, konfiguracja
- Karta urządzenia · model, nr seryjny, specyfikacja, konfiguracja → MAGAZYN · rzeczy z gwarancją (lokalizacja, gwarancja, paragon, reklamacje)
- Karta urządzenia · model, nr seryjny, specyfikacja, konfiguracja → Serwis i konserwacja · czyszczenie, bateria, aktualizacje firmware
- Serwis i konserwacja · czyszczenie, bateria, aktualizacje firmware → RZECZY OKRESOWE
- Do kupienia · wishlist, porównanie cen → FINANSE
- Projekty DIY → PROJEKTY

## TRENING
Aplikacja Django: `trening`

### Elementy
- Siła
- Cel · siła, kondycja, sylwetka
- JEDZENIE
- Cardio
- Log treningów · ćwiczenia, serie, ciężar, czas
- TRENING
- Plan tygodnia
- Mobilność
- Regeneracja · sen, dni wolne
- Pomiary i postępy
- Postęp OK?
- KALENDARZ
- RZECZY OKRESOWE
- Zmień plan

### Przejścia
- TRENING → Cel · siła, kondycja, sylwetka
- TRENING → Regeneracja · sen, dni wolne
- Cel · siła, kondycja, sylwetka → Plan tygodnia
- Regeneracja · sen, dni wolne → Plan tygodnia
- Plan tygodnia → Siła
- Plan tygodnia → Cardio
- Plan tygodnia → Mobilność
- Siła → Log treningów · ćwiczenia, serie, ciężar, czas
- Cardio → Log treningów · ćwiczenia, serie, ciężar, czas
- Mobilność → Log treningów · ćwiczenia, serie, ciężar, czas
- Log treningów · ćwiczenia, serie, ciężar, czas → Pomiary i postępy
- Pomiary i postępy → Postęp OK?
- Postęp OK? → Plan tygodnia (tak)
- Postęp OK? → Zmień plan (nie)
- Zmień plan → Plan tygodnia
- Plan tygodnia → KALENDARZ
- Cel · siła, kondycja, sylwetka → JEDZENIE (cele makro do suwaków)
- Plan tygodnia → RZECZY OKRESOWE (nawyk: cel tygodniowy, serie)

## Finanse
Aplikacja Django: `finanse`

### Elementy
- WYCIECZKI
- ELEKTRONIKA
- Oszczędności i cele · np. mieszkanie, działka
- Zakupy · ceny z partii w magazynie
- MAGAZYN
- Wydatki zmienne
- JEDZENIE
- PRACA
- Wynagrodzenie
- Podsumowanie miesiąca · plan vs wykonanie
- Podsumowanie roku · w tym koszty z rzeczy okresowych
- Budżet miesięczny
- FINANSE
- Przychody
- Najem · wpłaty od najemców
- Koszt VPS GCP · billing, alert budżetu
- Wydatki stałe
- RZECZY OKRESOWE · płatności cykliczne, koszty roczne
- Subskrypcje
- NIERUCHOMOŚĆ · najem, koszty mieszkań

### Przejścia
- FINANSE → Przychody
- Przychody → Wynagrodzenie
- Przychody → Najem · wpłaty od najemców
- Wynagrodzenie → Budżet miesięczny
- Najem · wpłaty od najemców → Budżet miesięczny
- Budżet miesięczny → Wydatki stałe
- Budżet miesięczny → Wydatki zmienne
- Budżet miesięczny → Oszczędności i cele · np. mieszkanie, działka
- Budżet miesięczny → Podsumowanie miesiąca · plan vs wykonanie
- Podsumowanie miesiąca · plan vs wykonanie → Podsumowanie roku · w tym koszty z rzeczy okresowych
- Wydatki stałe → Subskrypcje
- Wydatki stałe → Koszt VPS GCP · billing, alert budżetu
- Wydatki zmienne → Zakupy · ceny z partii w magazynie
- Najem · wpłaty od najemców → NIERUCHOMOŚĆ · najem, koszty mieszkań
- Wydatki stałe → NIERUCHOMOŚĆ · najem, koszty mieszkań
- Subskrypcje → RZECZY OKRESOWE · płatności cykliczne, koszty roczne
- Podsumowanie roku · w tym koszty z rzeczy okresowych → RZECZY OKRESOWE · płatności cykliczne, koszty roczne
- Zakupy · ceny z partii w magazynie → MAGAZYN
- Wydatki zmienne → JEDZENIE
- Wydatki zmienne → WYCIECZKI
- Wydatki zmienne → ELEKTRONIKA
- Wynagrodzenie → PRACA (kwota docelowa)

## baza danych
Aplikacja Django: `brak (model danych, podstawa kształtu danych w mock.py)`

### Elementy
- KALENDARZ · WYDARZENIE (etag, sync_token), · REGULA_POWTARZANIA
- RZECZY OKRESOWE · ZADANIE_OKRESOWE (rodzaj powtarzania), · WYKONANIE, NAWYK, · LEK (pola szyfrowane)
- JEDZENIE · PRZEPIS, WERSJA_PRZEPISU, · SKLADNIK_PRZEPISU, PRODUKT (makro na 100 g)
- BIBLIOTEKA · POZYCJA (typ, id z TMDB / IGDB / ISBN, · status, postęp, ocena)
- WIEDZA · SCIEZKA, CERTYFIKAT, ZAGADNIENIE · (samoocena), SESJA, MATERIAL
- MAGAZYN · PRZEDMIOT, PARTIA (ilość, ważność, cena), · RUCH (historia), WYPOZYCZENIE (loans), · GWARANCJA, REKLAMACJA
- WSPÓLNE · UZYTKOWNIK, KONTAKT (osoby), · LOKALIZACJA (dom › pokój › szafa › półka), · PRZYPOMNIENIE, DOKUMENT (pliki), · KATEGORIA, REJESTR_HASHY (sync)
- NIERUCHOMOŚĆ · MIESZKANIE, NAJEM (czynsz, kaucja, od–do), · WPLATA, OFERTA, DZIALKA
- FINANSE · TRANSAKCJA (kwota, kategoria, źródło), · BUDZET
- PRACA · APLIKACJA (kopia ogłoszenia, widełki, · podana kwota, status), WERSJA_CV, ETAP
- PROJEKTY · PARTIA_KOMBUCZY (daty, pomiary pH)
- TRENING · TRENING_LOG, POMIAR
- WYCIECZKI · WYJAZD, MIEJSCE (place_id, status), · OCENA (wizyta, kryteria, wróciłbym, kontekst)

### Przejścia
Relacje między modułami (WSPÓLNE jest powiązane ze wszystkimi modułami):
- MAGAZYN → JEDZENIE (PRODUKT ↔ PRZEDMIOT)
- MAGAZYN → FINANSE (PARTIA.cena → TRANSAKCJA)
- NIERUCHOMOŚĆ → FINANSE (WPLATA → TRANSAKCJA)
- WYCIECZKI → FINANSE (koszty → TRANSAKCJA)
- NIERUCHOMOŚĆ → WSPÓLNE (NAJEM.najemca → KONTAKT)
- PRACA → WSPÓLNE (rekruter → KONTAKT)
