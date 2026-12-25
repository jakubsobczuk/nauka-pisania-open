"""Wejście do aplikacji Nauka pisania. Uruchom: python main.py"""

import time
import json
import sys
from pathlib import Path

import wx

import dziennik
import jedna_kopia
import logika
import motyw
import profile_ucznia
import lekcje
import ustawienia
import wariant_publiczny
from okno import GlowneOkno

BLAD = ("Wystąpił błąd, zapisałem go w dzienniku. Możesz pisać dalej.")
PRZERWA_S = 60


def main():
    blokada = jedna_kopia.zajmij()
    if blokada is None:
        jedna_kopia.pokaz_dzialajaca()
        return
    okna = []
    motyw.ostre_czcionki()
    aplikacja = wx.App(False)
    profile = profile_ucznia.Profile(logika._katalog_baza())
    try:
        logika.ustaw_katalog_danych(profile.katalog())
    except profile_ucznia.BladProfilu as blad:
        profile.blad = str(blad)
        profile.aktywny = profile_ucznia.DOMYSLNY
        logika.ustaw_katalog_danych(profile.baza)
    dziennik.zainstaluj(profile.baza,
                        powiadamiacz(lambda: okna[0] if okna else None))
    u, _ = ustawienia.wczytaj(logika.sciezka_ustawien())
    motyw.przygotuj_aplikacje(aplikacja, u["motyw"])
    def zmien_profil(ident):
        przelacz_profil(profile, okna, ident, zmien_profil)

    okna.append(GlowneOkno())
    okna[0].profile_uczniow = profile
    okna[0].zmien_profil_callback = zmien_profil
    okna[0].Show()
    wx.CallAfter(otworz_start, okna[0])
    if profile.blad:
        wx.CallAfter(wx.MessageBox, profile.blad, "Profile uczniów", wx.OK)
    aplikacja.MainLoop()


def otworz_start(okno):
    """Ekran startowy, a przed nim ostrzeżenie o niepełnym pakiecie."""
    if wariant_publiczny.brakuje_dll() and wariant_publiczny.czytnik_ekranu():
        wx.MessageBox(wariant_publiczny.BRAK_DLL, "Nauka pisania",
                      wx.OK | wx.ICON_WARNING, okno)
    okno.pokaz_start(start_programu=True)


def przelacz_profil(profile, okna, ident, callback):
    """Przełączamy całe okno, a nie tylko nazwę: żadnego mieszania sesji."""
    stare = okna[0]
    stary_katalog = logika._katalog_baza()
    timer_byl = stare.timer.IsRunning()
    stare.timer.Stop()
    nowe = None
    try:
        nowy_katalog = profile.katalog(ident)
        logika.ustaw_katalog_danych(nowy_katalog)
        lekcje.dolacz_wlasne(nowy_katalog / lekcje.moje_lekcje.NAZWA_PLIKU)
        nowe = GlowneOkno()
        profile.wybierz(ident)
    except Exception as blad:
        if nowe is not None:
            nowe.timer.Stop()
            nowe.Destroy()
        logika.ustaw_katalog_danych(stary_katalog)
        lekcje.dolacz_wlasne(stare.sciezka_moich_lekcji())
        if timer_byl:
            stare.timer.Start(1000)
        wx.MessageBox("Nie udało się zmienić profilu: " + str(blad),
                      "Profile uczniów", wx.OK, stare)
        return False
    nowe.profile_uczniow = profile
    nowe.zmien_profil_callback = callback
    okna[0] = nowe
    nowe.Show()
    stare.Destroy()
    wx.CallAfter(nowe.pokaz_start, start_programu=True)
    return True


def powiadamiacz(pobierz_okno, zegar=time.monotonic):
    """Zwraca funkcję, która ogłasza błąd najwyżej raz na minutę."""
    ostatnio = [None]

    def powiadom():
        teraz = zegar()
        if ostatnio[0] is not None and teraz - ostatnio[0] < PRZERWA_S:
            return
        ostatnio[0] = teraz
        okno = pobierz_okno()
        if okno:
            okno.komunikat(BLAD, mow=True)
        else:
            wx.MessageBox("Program nie mógł się uruchomić. Opis błędu jest "
                          "w pliku dziennik.log.", "Nauka pisania",
                          wx.OK | wx.ICON_ERROR)

    return powiadom


def sprawdz_pakiet(raport):
    """Diagnostyka EXE bez otwierania okna, zapisywania postępów i mówienia."""
    wynik = {"ok": False}
    try:
        from wersja_exe import WERSJA_PUBLICZNA
        from lekcje import LEKCJE_PROGRAMU

        from mowa_publiczna import NVDA, SAPI
        NVDA()
        SAPI()
        biblioteki = [wariant_publiczny.dll()]
        wynik['wariant_publiczny'] = wariant_publiczny.aktywny()
        wynik['sapi'] = True
        podrecznik = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
        wynik.update({"wersja": WERSJA_PUBLICZNA, "lekcje": len(LEKCJE_PROGRAMU),
                      "nvda_dll": sorted(p.name for p in biblioteki),
                      "podrecznik": (podrecznik / "PODRECZNIK.md").is_file(),
                      "wx": wx.version()})
        wynik["ok"] = (wynik["wariant_publiczny"] and wynik["sapi"]
                       and wynik["lekcje"] >= 500 and bool(biblioteki)
                       and wynik["podrecznik"])
    except Exception as blad:
        wynik["blad"] = type(blad).__name__
    Path(raport).write_text(json.dumps(wynik, ensure_ascii=False), encoding="utf-8")
    return 0 if wynik["ok"] else 1


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--sprawdz-pakiet":
        sys.exit(sprawdz_pakiet(sys.argv[2]))
    main()
