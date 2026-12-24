"""Podpowiedzi, gdy błąd robi klawiatura, a nie palec.

Osoba niewidoma nie widzi lampki Caps Lock ani skrótu języka na pasku zadań,
więc bez podpowiedzi szuka winy w swoich palcach.
"""

import ctypes

import wx

POLSKIE = set("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ")
CAPS = "Caps Lock jest włączony, wyłącz go."
UKLAD = ("Klawiatura nie jest ustawiona na polską programisty. "
         "Windows i spacja zmienia układ.")
# Klawisz A z prawym Altem. Tak wpisuje się ą tylko w układzie programisty.
_A_Z_PRAWYM_ALTEM = 0x0641


def caps_lock():
    """Czy Caps Lock jest włączony."""
    return bool(wx.GetKeyState(wx.WXK_CAPITAL))


def uklad_polski():
    """Czy ą wpisuje się prawym Altem i klawiszem A."""
    try:
        klawisz = ctypes.windll.user32.VkKeyScanW(ctypes.c_wchar("ą"))
    except (AttributeError, OSError):
        return True  # nie wiadomo, więc bez straszenia
    return klawisz & 0xFFFF == _A_Z_PRAWYM_ALTEM


def rada(oczekiwany, wpisany):
    """Zdanie o przyczynie błędu albo "", gdy to zwykła pomyłka."""
    if oczekiwany != wpisany and oczekiwany == wpisany.swapcase():
        return CAPS if caps_lock() else ""
    if oczekiwany in POLSKIE or {oczekiwany.lower(), wpisany.lower()} == {"y", "z"}:
        return "" if uklad_polski() else UKLAD
    return ""


def rada_na_start(wzorzec):
    """Zdanie przed ćwiczeniem z polskimi literami przy złym układzie."""
    return UKLAD if POLSKIE & set(wzorzec) and not uklad_polski() else ""
