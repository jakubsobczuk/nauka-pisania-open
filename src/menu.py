"""Menu głównego okna: numery pozycji, napisy ze skrótami i metody.

Jedna lista zamiast osobnych Append i Bind. Nowa pozycja to jedna linia
w MENU i metoda o podanej nazwie w oknie. Używa tego okno.py od zadania P32.
"""

import wx

import motyw

# Numery poza zakresem wx.ID_* (5000-6000): 5006 to wx.ID_EXIT i zamykało okno.
ID_NASTEPNA = 9001
ID_POWTORZ = 9002
ID_PODSUMOWANIE = 9003
ID_WLASTY = 9004
ID_TRAUDNE = 9005
ID_CAS_60 = 9006
ID_CAS_120 = 9007
ID_STATYSTYKI = 9008
ID_DYKTANDO = 9009
ID_CZYTAJ_WZORZEC = 9010
ID_CZYTAJ_DALEJ = 9011
ID_STAN = 9012
ID_USTAWIENIA = 9013
ID_POMOC = 9014
ID_TRENING = 9015
ID_WIEKSZE = 9016
ID_MNIEJSZE = 9017
ID_NORMALNE = 9018
ID_POWTORZ_KOMUNIKAT = 9019
ID_RAPORT = 9020
ID_EKSPORT = 9021
ID_KLAWIATURA = 9022
ID_DYKTANDO_POZIOMY = 9023
ID_MOJE_LEKCJE = 9024
ID_CO_DALEJ = 9025
ID_KOPIA_ZAPISZ = 9026
ID_KOPIA_WCZYTAJ = 9027
ID_O_LEKCJI = 9028
ID_Z_PLIKU = 9029
ID_MOTYWY = 9030  # 9030-9033, kolejność jak motyw.NAZWY
ID_PIERWSZE_KROKI = 9034
ID_PO_SLOWIE = 9035
ID_PO_ZNAKU = 9036
ID_TRENING_SKROTOW = 9037
ID_KLAWIATURA_NUMERYCZNA = 9038
ID_ZLAP_KLAWISZ = 9039
ID_PODRECZNIK = 9040
ID_COFNIJ = 9041
ID_LITERUJ = 9042
ID_ZNAJDZ_LEKCJE = 9043
ID_SPRAWDZ_MOWE = 9044
ID_START = 9045
ID_PELNY_EKRAN = 9046
ID_WIZUALNA_KLAWIATURA = 9047
ID_WSKAZOWKA_KLAWISZA = 9048
ID_CENTRUM_NAUKI = 9049
ID_AKTUALIZACJE = 9050

__all__ = [nazwa for nazwa in globals() if nazwa.startswith("ID_")]

# None to linia oddzielająca, reszta: (numer, napis i skrót, nazwa metody okna).
MENU = [
    ("&Lekcje", [
        (ID_START, "Ekran startowy\tCtrl+Shift+H", "pokaz_start"),
        None,
        (ID_NASTEPNA, "Następna lekcja\tCtrl+N", "nastepna_lekcja"),
        (ID_POWTORZ, "Powtórz lekcję\tCtrl+R", "powtorz_lekcje"),
        (ID_COFNIJ, "Cofnij do błędu\tCtrl+E", "cofnij_do_bledu"),
        (ID_ZNAJDZ_LEKCJE, "Znajdź lekcję...\tCtrl+F", "znajdz_lekcje"),
        (ID_CO_DALEJ, "Co dalej?\tCtrl+P", "co_dalej"),
        (ID_O_LEKCJI, "O tej lekcji\tCtrl+I", "o_biezacej_lekcji"),
        None,
        (ID_WLASTY, "Własny tekst do ćwiczenia\tCtrl+U", "wlasny_tekst"),
        (ID_Z_PLIKU, "Własny tekst z pliku...\tCtrl+Shift+U", "tekst_z_pliku"),
        (ID_MOJE_LEKCJE, "Moje lekcje...\tCtrl+L", "edytuj_lekcje"),
        None,
        (wx.ID_EXIT, "Zakończ\tCtrl+Q", "zakoncz"),
    ]),
    ("Ćw&iczenia", [
        (ID_TRENING, "Ćwicz trudne znaki\tCtrl+G", "trening"),
        (ID_PO_SLOWIE, "Ćwicz po słowie\tF7", "cwicz_po_slowie"),
        (ID_PO_ZNAKU, "Ćwicz po znaku\tF8", "cwicz_po_znaku"),
        (ID_DYKTANDO, "Dyktando\tCtrl+Y", "start_dyktando"),
        (ID_DYKTANDO_POZIOMY, "Dyktando z poziomami\tCtrl+Shift+Y",
         "dyktando_z_poziomami"),
        (ID_CAS_60, "Tryb na czas 60 s\tCtrl+T", "start_tryb_czasowy"),
        (ID_CAS_120, "Tryb na czas 120 s\tCtrl+Shift+T", "start_tryb_czasowy"),
        None,
        (ID_KLAWIATURA, "Poznaj klawiaturę\tCtrl+K", "poznaj_klawiature"),
        (ID_KLAWIATURA_NUMERYCZNA, "Klawiatura numeryczna\tCtrl+Shift+N",
         "klawiatura_numeryczna"),
        (ID_ZLAP_KLAWISZ, "Złap klawisz\tCtrl+Shift+G", "zlap_klawisz"),
        (ID_TRENING_SKROTOW, "Trening skrótów\tF9", "trening_skrotow"),
    ]),
    ("&Czytanie", [
        (ID_CZYTAJ_WZORZEC, "Czytaj wzorzec\tF2", "czytaj_wzorzec"),
        (ID_CZYTAJ_DALEJ, "Czytaj dalszy ciąg\tF3", "czytaj_dalej"),
        (ID_STAN, "Stan ćwiczenia\tF4", "stan_cwiczenia"),
        (ID_POWTORZ_KOMUNIKAT, "Powtórz komunikat\tF5", "powtorz_komunikat"),
        (ID_LITERUJ, "Literuj następne słowo\tF6", "literuj"),
        (ID_WSKAZOWKA_KLAWISZA, "Podpowiedź klawisza i palca\tCtrl+Shift+F2",
         "powiedz_klawisz"),
    ]),
    ("&Nauka", [
        (ID_CENTRUM_NAUKI, "Centrum nauki\tCtrl+Shift+M", "centrum_nauki"),
    ]),
    ("&Postępy", [
        (ID_PODSUMOWANIE, "Podsumowanie postępów\tCtrl+S", "podsumowanie"),
        (ID_TRAUDNE, "Trudne znaki z tej lekcji\tCtrl+D", "trudne_znaki"),
        (ID_STATYSTYKI, "Statystyki\tCtrl+B", "statystyki_okno"),
        (ID_RAPORT, "Raport postępów\tCtrl+Shift+B", "raport"),
        (ID_EKSPORT, "Zapisz wyniki do pliku...\tCtrl+Shift+E", "zapisz_wyniki"),
        (ID_KOPIA_ZAPISZ, "Zapisz kopię postępów...\tCtrl+Shift+K",
         "zapisz_kopie"),
        (ID_KOPIA_WCZYTAJ, "Wczytaj kopię postępów...\tCtrl+Shift+O",
         "wczytaj_kopie"),
        None,
        (ID_USTAWIENIA, "Ustawienia\tCtrl+,", "otworz_ustawienia"),
    ]),
    ("&Widok", [
        (ID_PELNY_EKRAN, "Pełny ekran\tF11", "przelacz_pelny_ekran"),
        (ID_WIZUALNA_KLAWIATURA, "Pokaż lub ukryj klawiaturę\tCtrl+Shift+J",
         "przelacz_klawiature"),
        None,
        (ID_WIEKSZE, "Większa czcionka\tCtrl++", "zmien_czcionke"),
        (ID_MNIEJSZE, "Mniejsza czcionka\tCtrl+-", "zmien_czcionke"),
        (ID_NORMALNE, "Normalna czcionka\tCtrl+0", "zmien_czcionke"),
        None,
    ] + [
        (ID_MOTYWY + i, "{}\tCtrl+{}".format(nazwa, i + 1), "zmien_motyw")
        for i, (_, nazwa) in enumerate(motyw.NAZWY)
    ]),
    ("Po&moc", [
        (ID_POMOC, "Skróty i opis trybów\tF1", "pomoc"),
        (ID_PIERWSZE_KROKI, "Pierwsze kroki: gdzie położyć palce\tShift+F1",
         "pierwsze_kroki"),
        (ID_PODRECZNIK, "Podręcznik\tCtrl+F1", "pokaz_podrecznik"),
        (ID_SPRAWDZ_MOWE, "Sprawdź mowę\tCtrl+Shift+F1", "sprawdz_mowe"),
        (ID_AKTUALIZACJE, "Sprawdź aktualizacje\tCtrl+Shift+A", "sprawdz_aktualizacje"),
    ]),
]


def zbuduj(okno):
    """Tworzy pasek menu i łączy każdą pozycję z metodą okna.

    Pozycja bez metody w oknie jest pomijana, więc pojawi się sama, gdy
    metoda o nazwie z listy MENU powstanie.
    """
    pasek = wx.MenuBar()
    for tytul, pozycje in MENU:
        menu, linia = wx.Menu(), False
        for pozycja in pozycje:
            if pozycja is None:
                linia = menu.GetMenuItemCount() > 0
                continue
            numer, napis, metoda = pozycja
            if not hasattr(okno, metoda):
                continue
            if linia:
                menu.AppendSeparator()
                linia = False
            if ID_MOTYWY <= numer < ID_MOTYWY + len(motyw.NAZWY):
                menu.AppendRadioItem(numer, napis)
            elif numer == ID_WIZUALNA_KLAWIATURA:
                menu.AppendCheckItem(numer, napis)
            else:
                menu.Append(numer, napis)
            okno.Bind(wx.EVT_MENU, getattr(okno, metoda), id=numer)
        if menu.GetMenuItemCount():
            pasek.Append(menu, tytul)
    okno.SetMenuBar(pasek)
