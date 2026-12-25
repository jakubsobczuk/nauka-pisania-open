# Testy ręczne przed wydaniem

Na czystej instalacji Windows 11 z aktualnym NVDA:
1. Zainstaluj bez administratora, sprawdź odczyt kreatora i skrót w menu Start.
2. Przejdź cały ekran za pomocą Tab i Shift+Tab. Sprawdź nazwę, rolę, stan oraz kolejność fokusu.
3. Przejdź pierwsze kroki, pełną lekcję, dyktando i powtórkę błędu; sprawdź komunikaty i dźwięki.
4. Otwórz Centrum nauki, utwórz profil, przełącz go i sprawdź rozdzielenie wyników.
5. Zapisz kopię, wczytaj ją i sprawdź postępy po ponownym uruchomieniu.
6. Otwórz sprawdzanie aktualizacji, sprawdź tryb offline oraz przyciski klawiaturą.
7. Zweryfikuj motywy, dużą czcionkę i skalowanie wyświetlacza.
8. Zaktualizuj i odinstaluj program. Potwierdź zachowanie danych użytkownika.
9. Uruchom wersję przenośną; sprawdź ją również bez NVDA.
10. Przeskanuj końcowe pliki ochroną Windows i sprawdź sumy kontrolne.

## Dodatkowe przypadki

11. Powtórz instalację i pierwszą lekcję na Windows 10 x64. Zanotuj kompilację systemu, NVDA i model monitora brajlowskiego.
12. Podczas sprawdzania aktualizacji przejdź klawiszem Tab na inny przycisk. Po odpowiedzi fokus nie powinien się sam przesunąć. Przy utracie połączenia przycisk Sprawdź ma znów być dostępny.
13. Sprawdź komunikaty na rzeczywistym monitorze brajlowskim, przełączenie z SAPI na NVDA oraz brak czytania danych ćwiczeń po zablokowaniu ekranu.
14. Sprawdź skalę 100%, 150%, 200% i duży rozmiar czcionki; wszystkie przyciski muszą być osiągalne klawiaturą.
15. Zmierz czas od Enter na skrócie do pierwszego używalnego okna (3 próby) i zanotuj konfigurację sprzętu. Oddziel ten wynik od pomiaru diagnostyki automatycznej.
16. Wyłącz NVDA i uruchom program. Powinien mówić po polsku. W ustawieniach zmień głos i tempo, posłuchaj próbki, zapisz i sprawdź, czy komunikaty mają ten głos.
17. W spisie lekcji (Ctrl+F) wybierz poziom, potem temat. Po każdej zmianie powinna paść liczba znalezionych lekcji, a na liście mają zostać tylko lekcje z wybranego działu.

Wynik każdego przypadku zapisz jako: zaliczony / niezaliczony / nie dotyczy, wersja systemu, wersja NVDA, commit, identyfikator przebiegu i krótki opis. Nie dołączaj rzeczywistych danych uczniów.
