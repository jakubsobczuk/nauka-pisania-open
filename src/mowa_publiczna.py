"""Mowa i brajl w publicznym wariancie: oficjalna DLL NVDA oraz systemowe SAPI."""
import ctypes
from ctypes import wintypes

import glosy
import wariant_publiczny


def bezpieczny_pulpit():
    """Nie przekazuj tekstu na ekran blokady ani na pulpit bezpieczny."""
    try:
        user = ctypes.WinDLL("user32", use_last_error=True)
        user.OpenInputDesktop.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        user.OpenInputDesktop.restype = wintypes.HANDLE
        user.GetUserObjectInformationW.argtypes = [
            wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD)]
        user.GetUserObjectInformationW.restype = wintypes.BOOL
        user.CloseDesktop.argtypes = [wintypes.HANDLE]
        user.CloseDesktop.restype = wintypes.BOOL
        h = user.OpenInputDesktop(0, False, 1)
        if not h:
            return False
        try:
            name = ctypes.create_unicode_buffer(256)
            need = wintypes.DWORD()
            return bool(user.GetUserObjectInformationW(h, 2, name, ctypes.sizeof(name),
                         ctypes.byref(need))) and name.value.casefold() == "default"
        finally:
            user.CloseDesktop(h)
    except (OSError, AttributeError):
        return False


class NVDA:
    def __init__(self, biblioteka=None):
        self.lib = biblioteka if biblioteka is not None else ctypes.WinDLL(str(wariant_publiczny.dll()))
        for name, args in (
            ("nvdaController_testIfRunning", []),
            ("nvdaController_speakText", [ctypes.c_wchar_p]),
            ("nvdaController_brailleMessage", [ctypes.c_wchar_p]),
            ("nvdaController_cancelSpeech", []),
        ):
            f = getattr(self.lib, name)
            f.argtypes = args
            f.restype = ctypes.c_long

    def aktywny(self):
        return self.lib.nvdaController_testIfRunning() == 0

    @staticmethod
    def _sprawdz(kod):
        if kod:
            raise OSError(kod, "NVDA Controller Client nie wykonał polecenia")

    def output(self, tekst, interrupt=False):
        if interrupt:
            self._sprawdz(self.lib.nvdaController_cancelSpeech())
        self._sprawdz(self.lib.nvdaController_speakText(tekst))

    def braille(self, tekst):
        self._sprawdz(self.lib.nvdaController_brailleMessage(tekst))


class SAPI:
    def __init__(self, glos=None, opis=None):
        if glos is None:
            import win32com.client
            glos = win32com.client.Dispatch("SAPI.SpVoice")
        self.glos = glos
        self.opis = opis  # glosy.Glos, którym mówi, jeśli wiadomo

    def output(self, tekst, interrupt=False):
        # Asynchronicznie, zwykły tekst (nie XML), opcjonalnie przerwij kolejkę.
        self.glos.Speak(tekst, 1 | 16 | (2 if interrupt else 0))


def sapi(ident="", tempo="systemowe"):
    """Mowa Windows wybranym głosem, a bez wyboru polskim."""
    mowa = SAPI()
    mowa.opis = glosy.ustaw(mowa.glos, ident, tempo)
    return mowa


def sapi_z_ustawien():
    import logika  # dopiero tutaj, bo ustawienia zależą od wybranego profilu
    u = logika.wczytaj_ustawienia()
    return sapi(u["glos_windows"], u["tempo_mowy"])


class PublicznaMowa:
    def __init__(self, nvda_fabryka=NVDA, sapi_fabryka=sapi_z_ustawien,
                 pulpit=bezpieczny_pulpit):
        self._sapi_fabryka, self._pulpit = sapi_fabryka, pulpit
        self.sapi = None
        try:
            self.nvda = nvda_fabryka()
        except (OSError, AttributeError):
            self.nvda = None

    def output(self, tekst, interrupt=False):
        if not self._pulpit():
            raise RuntimeError("Bezpieczny ekran; pomijam komunikat")
        if self.nvda is not None and self.nvda.aktywny():
            if self.sapi is not None and interrupt:
                # Zamknij kolejkę mowy systemowej po przełączeniu na NVDA.
                self.sapi.output("", interrupt=True)
            self.nvda.output(tekst, interrupt=interrupt)
        else:
            if self.sapi is None:
                self.sapi = self._sapi_fabryka()
            self.sapi.output(tekst, interrupt=interrupt)

    def glos_windows(self):
        """Głos użyty zamiast NVDA albo None, gdy mówi NVDA."""
        if self.sapi is None or (self.nvda is not None and self.nvda.aktywny()):
            return None
        return self.sapi.opis

    def braille(self, tekst):
        if self._pulpit() and self.nvda is not None and self.nvda.aktywny():
            self.nvda.braille(tekst)
