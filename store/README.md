# Budowanie i weryfikacja pakietu Windows

Repozytorium używa wyłącznie NVDA Controller Client i SAPI. Workflow publiczny-test.yml uruchamia pełne testy, buduje EXE, ZIP, instalator i MSIX oraz skanuje EXE i instalator przez Microsoft Defender. Artefakt jest kandydatem testowym, nie certyfikatem ani podpisem cyfrowym. Nie wyłączaj ochrony Windows.

Po zalogowaniu do Partner Center, rezerwacji nazwy i sprawdzeniu warunków redystrybucji:
- pobierz Product identity: Package/Identity/Name, Package/Identity/Publisher oraz Publisher display name;
- przygotuj ZIP wersji docelowej, uruchom `python store/msix.py NaukaPisania-Publiczna-TEST.zip layout --version 1.0.0.0 --name "Nazwa_z_Partner_Center" --publisher "CN=identyfikator_z_Partner_Center" --publisher-display "Nazwa_z_Partner_Center"`;
- skompiluj MakeAppx.exe pack /d layout /p NaukaPisania.msix;
- na osobnym testowym Windows zweryfikuj instalację, brajl i NVDA, działanie profili, kopii, aktualizacji sklepowej oraz zachowanie danych. W pakiecie Store sprawdzanie aktualizacji należy przekierować do Store, a mechanizm danych sprawdzić w izolacji MSIX.
- po pozytywnych testach i akceptacji właściciela prześlij MSIX do certyfikacji Store; Microsoft podpisuje pakiety MSIX dopiero po certyfikacji.

Źródła:
- https://learn.microsoft.com/en-us/windows/msix/desktop/desktop-to-uwp-manual-conversion
- https://learn.microsoft.com/en-us/windows/msix/package/create-app-package-with-makeappx-tool
- https://learn.microsoft.com/en-us/windows/apps/publish/store-readiness-checklist

## Zgłoszenie fałszywego wykrycia

https://www.microsoft.com/en-us/wdsi/filesubmission — wybierz Software developer i podaj rzeczywisty produkt, konkretny komunikat oraz wersję. Prześlij NaukaPisania.exe lub NaukaPisania-Setup-x64.exe tylko po zgodzie na przekazanie pliku. Zalogowanie do konta i ewentualna weryfikacja należą do właściciela. Nie twierdź, że wystąpiło wykrycie, jeżeli nie wystąpiło; wybierz opcję weryfikacji pliku, jeżeli jest dostępna.

