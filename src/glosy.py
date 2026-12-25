"""Głosy Windows, którymi program mówi, gdy NVDA nie działa.

SAPI wylicza tylko część zainstalowanych głosów. Te dodane w Ustawieniach
Windows są w osobnym spisie, ale działają tak samo.
"""

from typing import NamedTuple

POLSKI = "415"  # kod języka polskiego w spisie głosów
SPIS_WINDOWS = r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech_OneCore\Voices"

# klucz w ustawieniach, nazwa na liście, tempo SAPI od -10 do 10
TEMPA = (
    ("systemowe", "Jak w systemie Windows", None),
    ("bardzo_wolno", "Bardzo wolno", -6),
    ("wolno", "Wolno", -3),
    ("zwykle", "Zwykłe", 0),
    ("szybko", "Szybko", 4),
    ("bardzo_szybko", "Bardzo szybko", 8),
)
PROBKA = "Tak brzmi ten głos. Zażółć gęślą jaźń."
BRAK_POLSKIEGO = (
    "W Windows nie ma polskiego głosu, więc komunikaty czyta głos w innym "
    "języku. Dodaj polski głos: Ustawienia, Czas i język, Mowa, Dodaj głosy. "
    "Możesz też włączyć NVDA.")
# Obcy głos przeczyta polskie zdanie niezrozumiale, to da się usłyszeć.
BRAK_POLSKIEGO_ANG = ("This computer has no Polish voice. Add one in Windows "
                      "Settings, Time and language, Speech.")


class Glos(NamedTuple):
    ident: str
    nazwa: str
    polski: bool
    token: object


def _utworz(nazwa):
    import win32com.client
    return win32com.client.Dispatch(nazwa)


def _opis(token):
    try:
        jezyki = token.GetAttribute("Language").lower().split(";")
    except Exception:  # com_error: głos nie podaje języka
        jezyki = ()
    return Glos(token.Id, token.GetDescription(), POLSKI in jezyki, token)


def spis(sapi=None, utworz=_utworz):
    """Zainstalowane głosy, polskie na początku."""
    def z_sapi():
        return (sapi or utworz("SAPI.SpVoice")).GetVoices()

    def z_ustawien_windows():
        kategoria = utworz("SAPI.SpObjectTokenCategory")
        kategoria.SetId(SPIS_WINDOWS, False)
        return kategoria.EnumerateTokens()

    wynik = []
    for wylicz in (z_sapi, z_ustawien_windows):
        try:
            tokeny = wylicz()
            wynik += [_opis(tokeny.Item(i)) for i in range(tokeny.Count)]
        except Exception:  # com_error: ten spis jest pusty albo go nie ma
            continue
    return sorted(wynik, key=lambda glos: not glos.polski)


def ustaw(sapi, ident="", tempo="systemowe", utworz=_utworz):
    """Ustawia głos i tempo. Zwraca głos, którym SAPI będzie mówić.

    Bez wyboru, albo gdy wybrany głos zniknął, bierze polski. Domyślny głos
    Windows zostaje, jeśli jest polski albo żadnego polskiego nie ma.
    """
    glos = _opis(sapi.Voice)
    if ident or not glos.polski:
        glosy = spis(sapi, utworz)
        nowy = next((g for g in glosy if g.ident == ident), None)
        if nowy is None and not glos.polski:
            nowy = next((g for g in glosy if g.polski), None)
        if nowy is not None:
            sapi.Voice = nowy.token
            glos = nowy
    rate = {klucz: ile for klucz, _, ile in TEMPA}[tempo]
    if rate is not None:
        sapi.Rate = rate
    return glos
