# Historia zmian

## 1.1.0

### Lekcje

- Kurs ma siedem poziomów, a każdy dzieli się na tematy. W spisie lekcji (Ctrl+F) są listy „Poziom” i „Temat”. Ctrl+I podaje poziom i temat lekcji. Ctrl+P mówi, ile lekcji poziomu jest zaliczonych, a raport (Ctrl+Shift+B) podaje to dla wszystkich poziomów.
- Podobne lekcje stoją obok siebie. Najpierw są klawisze, znaki i zdania, potem ortografia, słownictwo oraz miejsca i sytuacje, a na końcu długie teksty.
- W 202 lekcjach zamiast par podwojonych słów są zwykłe zdania.
- 36 lekcji ma jaśniejsze nazwy, na przykład „Sylaby” zamiast „Przystanki”. Zaliczenia i rekordy zostają.

### Mowa bez NVDA

- Program sam wybiera polski głos Windows, także gdy w systemie domyślny jest głos w innym języku.
- W ustawieniach można wybrać głos i tempo mowy oraz od razu ich posłuchać.
- Gdy w Windows nie ma polskiego głosu, program o tym mówi i podaje, jak go dodać.
- Próba mowy (Ctrl+Shift+F1) mówi, czy słychać NVDA, czy głos Windows.

### Aktualizacje i budowa programu

- Sprawdzanie aktualizacji działa też wtedy, gdy wiele osób ma ten sam adres internetowy, na przykład w szkole.
- Przed każdym wydaniem biblioteka NVDA jest budowana z dołączonych źródeł i porównywana z oficjalną. Potwierdza to, że źródła są kompletne.
- Przebieg ćwiczenia jest oddzielony od głównego okna, więc łatwiej go rozwijać i sprawdzać.

## 1.0.1

### Lekcje

- Lekcje są we właściwej kolejności. Polskie znaki zaczynają się w lekcji 30, wielkie litery w 36, a cyfry w 45. W wersji 1.0.0 po lekcji 18 były od razu długie teksty.
- Poprawione literówki, błędy rzeczowe i niezrozumiałe zdania. Zmiany są w 58 lekcjach, w tym nowe nazwy 25 lekcji. Zaliczenia i rekordy zostają.
- Pytania i odpowiedzi w quizie skrótów mają losową kolejność.

### Bezpieczeństwo postępów

- Plik zajęty na chwilę przez inny program, na przykład antywirus albo OneDrive, nie traci już ustawień, rekordów ani zakładek.

### Instalacja

- Program ostrzega, gdy obok niego brakuje biblioteki NVDA, czyli pliku nvdaControllerClient.dll.
- Skróty w menu Start i na pulpicie nazywają się „Nauka pisania”, bez słowa „test”. Instalator usuwa stare skróty.
- Wydanie nie zawiera już osobnego pliku NaukaPisania.exe, bo bez biblioteki NVDA nie obsługuje on brajla. Dołączone są źródła tej biblioteki.
- Wydanie powstaje dopiero po testach dokładnie tych plików, które się pobiera.

## 1.0.0 (24 grudnia 2026)

- Poprawiona organizacja i nawigacja, obsługa NVDA, czytelność i motywy.
- 582 lekcje (192 nowe teksty w 48 kategoriach), diagnostyka mowy i dodatkowe testy aktualizacji.
- Jedyny backend NVDA/SAPI; uporządkowane katalogi kodu, testów i zasobów.
- Rozbudowane lekcje i tryby treningowe, centrum nauki i lokalne profile.
- Poprawki wydajności i trwałości danych, kopie i raporty.
- Dokumentacja projektu, MIT dla własnego kodu, instalator użytkownika Windows i pakiet przenośny.
- Ręczne sprawdzanie aktualizacji, jednoznaczne wersjonowanie oraz SHA-256.
- Czysty pakiet źródeł bez historii Git i dokumentów roboczych.

- Przypięte wersje zależności pośrednich i identyfikatory kroków Actions; kontrola spójności i raport rozmiarów oraz diagnostyki EXE.
- Ograniczony zestaw modułów pakowanych do EXE, wspólne wersjonowanie instalatora i MSIX, dodatkowe kontrole kompletności pakietów.
- Poprawione zachowanie fokusu i obsługa nieoczekiwanych błędów w oknie aktualizacji.
- Szybki start, angielski README i lista warunków publikacji (w tym weryfikacja źródeł NVDA).
