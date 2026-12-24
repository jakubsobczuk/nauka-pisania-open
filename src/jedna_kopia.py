"""Jeden działający program naraz.

Exe startuje kilka sekund w ciszy, więc łatwo nacisnąć Enter drugi raz.
Dwa programy mówiłyby jednocześnie i zapisywały te same pliki. Drugi
przenosi więc użytkownika do okna pierwszego i kończy pracę.
"""

import ctypes
import time
from ctypes import wintypes

NAZWA = "NaukaPisania-jedna-kopia"
TYTUL = "Nauka pisania"
_JUZ_JEST = 183  # ERROR_ALREADY_EXISTS
_PRZYWROC = 9    # SW_RESTORE

_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_user32 = ctypes.WinDLL("user32", use_last_error=True)
_kernel32.CreateMutexW.restype = wintypes.HANDLE
_kernel32.CreateMutexW.argtypes = (wintypes.LPVOID, wintypes.BOOL,
                                   wintypes.LPCWSTR)
_kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
_user32.GetLastActivePopup.restype = wintypes.HWND
for _nazwa in ("GetLastActivePopup", "SetForegroundWindow", "IsIconic",
               "IsWindowVisible"):
    getattr(_user32, _nazwa).argtypes = (wintypes.HWND,)
_user32.ShowWindow.argtypes = (wintypes.HWND, ctypes.c_int)
for _nazwa in ("GetWindowTextW", "GetClassNameW"):
    getattr(_user32, _nazwa).argtypes = (wintypes.HWND, wintypes.LPWSTR,
                                         ctypes.c_int)
_FUNKCJA = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
_user32.EnumWindows.argtypes = (_FUNKCJA, wintypes.LPARAM)


def zajmij(nazwa=NAZWA):
    """Zwraca uchwyt, gdy to pierwszy program, albo None, gdy drugi.

    Windows zwalnia uchwyt sam, także po awarii programu.
    """
    uchwyt = _kernel32.CreateMutexW(None, False, nazwa)
    if uchwyt and ctypes.get_last_error() == _JUZ_JEST:
        _kernel32.CloseHandle(uchwyt)
        return None
    return uchwyt or 0  # bez blokady lepiej działać, niż się nie uruchomić


def zwolnij(uchwyt):
    if uchwyt:
        _kernel32.CloseHandle(uchwyt)


def _napis(funkcja, okno):
    bufor = ctypes.create_unicode_buffer(256)
    funkcja(okno, bufor, 256)
    return bufor.value


def znajdz_okno(tytul=TYTUL, tylko_widoczne=True):
    """Główne okno działającego programu albo None.

    Klasa okna odróżnia je od folderu o tej samej nazwie w Eksploratorze.
    """
    znalezione = []

    @_FUNKCJA
    def sprawdz(okno, _):
        if (_napis(_user32.GetWindowTextW, okno) == tytul
                and _napis(_user32.GetClassNameW, okno).startswith("wxWindow")
                and (not tylko_widoczne or _user32.IsWindowVisible(okno))):
            znalezione.append(okno)
        return True

    _user32.EnumWindows(sprawdz, 0)
    return znalezione[0] if znalezione else None


def _na_wierzch(okno):
    if _user32.IsIconic(okno):
        _user32.ShowWindow(okno, _PRZYWROC)
    # Gdy otwarte jest okno dialogowe, fokus ma dostać ono.
    _user32.SetForegroundWindow(_user32.GetLastActivePopup(okno) or okno)


def pokaz_dzialajaca(czekaj_s=15, znajdz=znajdz_okno, na_wierzch=_na_wierzch,
                     zegar=time.monotonic, spij=time.sleep):
    """Przenosi do okna pierwszego programu; czeka, aż ono powstanie."""
    koniec = zegar() + czekaj_s
    while True:
        okno = znajdz()
        if okno:
            na_wierzch(okno)
            return True
        if zegar() >= koniec:
            return False
        spij(0.2)
