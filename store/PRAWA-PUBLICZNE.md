# Licencje wariantu NVDA i SAPI

W tym wariancie nie dołącza się pakietu accessible-output2 ani jego DLL PCTKUSR, SAAPI32, ZDSRAPI, dolapi. Nie deklaruje się obsługi innych czytników przez te sterowniki.

NVDA Controller Client x64 pochodzi z oficjalnego SDK NV Access, wersja 2026.3.3, pozostawiony bez zmian i umieszczony jako osobny plik nvdaControllerClient.dll obok EXE (możliwy do wymiany na zgodną wersję). LGPL 2.1: plik licencji i SHA-256 w katalogu licencje. Źródła upstream (dostępne bez opłat):
- https://github.com/nvaccess/nvda/tree/release-2026.3.3
- https://github.com/nvaccess/nvda/tree/aeb7ab8b3511808fcf4919dc8a08707957f6c8c3
- https://download.nvaccess.org/releases/2026.3.3/

Dokumentacja NV Access zezwala na dystrybucję DLL i opisuje procedurę kompilacji: scons source client. Zapewnij odbiorcom odpowiadające kompletne źródła zgodnie z LGPL 2.1, w tym zależności wymagane przez upstream. Do wydań od wersji 1.0.1 dołączone jest archiwum kodu upstream z tego samego commitu. Licencje pozostałych dystrybucji Python są w katalogu licencje.

SAPI wykorzystuje instalowane w Windows komponenty systemowe przez pywin32. Bez NVDA nie ma komunikatów brajlowskich. Mowa i brajl na pulpicie bezpiecznym są wstrzymywane. Przed wypuszczeniem tej wersji wykonaj rzeczywiste testy NVDA, monitorów brajlowskich i systemowej mowy oraz jeśli planujesz podpisywanie przez SignPath, uzyskaj zgodę usługi. Program nie jest podpisany cyfrowo.

Kompilacja sprawdza sumy SHA-256 dokładnie tego SDK, biblioteki i licencji oraz archiwum kodu upstream. Sumy zweryfikowano przy pobraniu z oficjalnych adresów podczas pierwszej kompilacji, a następnie przypięto. Nie są to niezależnie opublikowane sumy od producenta.
