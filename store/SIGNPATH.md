# Podpisywanie dla projektu open source (SignPath)

Status: przygotowane do dalszej konfiguracji, certyfikat nie został wydany.

## Składniki wydania

Wersja publiczna wykorzystuje oficjalny SDK NV Access 2026.3.3 i systemową mowę SAPI. Zobacz PRAWA-PUBLICZNE.md. Przed dystrybucją sprawdź kompletność odpowiadających źródeł i dokonaj ręcznych testów NVDA i brajla.

## Wniosek

- https://signpath.org/
- Warunki: https://signpath.org/terms
- Oficjalna integracja: https://github.com/SignPath/github-action-submit-signing-request
- Przykład: https://github.com/SignPath/demo-github-actions

SignPath wymaga publicznego, aktywnego projektu open source z licencją OSI, opublikowanym oprogramowaniem i bez nieuprawnionych zamkniętych komponentów. Wniosek wymaga czystego publicznego repozytorium i zaakceptowania zasad przez właściciela. W bezpłatnej usłudze podpis wskazuje wydawcę SignPath Foundation, a nie prywatny certyfikat autora.

## Plan automatyzacji po akceptacji

Plik signpath.yml.example jest szablonem dla izolowanego wariantu NVDA i SAPI, nie aktywnym workflow; nie podpisuje obcej DLL NVDA. Przed pierwszym użyciem zweryfikuj definicje artefaktów w SignPath i zamień testowe nazwy na docelowe. Po uzyskaniu akceptacji, potwierdzeniu licencji i weryfikacji konfiguracji:
1. W SignPath utwórz projekt, politykę podpisywania oraz definicje artefaktów dla aplikacji i instalatora. Uzyskaj Organization ID oraz token API.
2. W GitHub skonfiguruj sekret SIGNPATH_API_TOKEN i zmienne SIGNPATH_ORGANIZATION_ID, SIGNPATH_PROJECT_SLUG, SIGNPATH_POLICY_SLUG, SIGNPATH_EXE_CONFIG, SIGNPATH_SETUP_CONFIG. Nie zapisuj tokenu w pliku ani w komunikacie.
3. Umieść szablon w .github/workflows/signpath-release.yml i ogranicz jego uruchamianie do chronionej głównej gałęzi oraz zatwierdzonego środowiska signpath-release. Ustaw wymaganie akceptacji przez opiekuna projektu i aktualizuj pin akcji do zweryfikowanego commita upstream.
4. Najpierw podpisz aplikację EXE. Dopiero potem spakuj ją do ZIP i zbuduj instalator. Podpisz instalator osobno. Sprawdź Authenticode i oblicz nowe sumy SHA-256 po podpisaniu. Zatwierdź pliki ręcznie przed wydaniem.
5. SignPath nie gwarantuje natychmiastowej reputacji SmartScreen ani braku alarmów Defender.

Kandydat nie jest jeszcze podpisany. Nie zamieniaj istniejących plików pod tą samą wersją; opublikuj nowy numer po weryfikacji.
