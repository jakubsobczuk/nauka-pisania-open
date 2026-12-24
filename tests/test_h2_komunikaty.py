"""H2: komunikaty błędów i ostrzeżeń są pełnymi zdaniami po polsku.

Zasady dla każdego komunikatu widocznego dla użytkownika (messagebox,
mowa, pole komunikatu):
- pełne zdanie: zaczyna się wielką literą, kończy kropką, wykrzyknikiem
  albo znakiem pytania,
- bez symboli i trudnych skrótów: zakaz "->", "..." i emoji,
- nie pusty.

Test zbiera komunikaty na trzy sposoby:
1. skan AST wywołań wx.MessageBox / wx.MessageDialog w modułach
   aplikacji (tylko argumenty będące stałym tekstem; zmienne omijamy,
   bo ich treść powstaje w czasie wykonywania — te sprawdzają testy
   runtime poniżej),
2. skan AST podnoszeń błędów BladTekstu / BladKopii / BladPliku,
3. wywołania generatorów komunikatów w czasie testu.

Etykiety menu i przycisków z "..." (konwencja Windows, np. "Szczegóły...")
są etykietami sterowania, nie komunikatami — test ich nie obejmuje.
"""
import ast
from pathlib import Path

import pytest

KATALOG = Path(__file__).resolve().parents[1] / "src"

# Zakazane zakresy emoji (strzałki, symboliki, emodżi).
ZAKRESY_EMOJI = ((0x2190, 0x27BF), (0x2B00, 0x2BFF), (0x1F000, 0x1FAFF))

# Wyjątki z własnymi, statycznymi komunikatami.
BLEDY = {"BladTekstu", "BladKopii", "BladPliku"}

# Funkcje zagnieżdżone wx.MessageBox/wx.MessageDialog: bierzemy pierwszy
# argument (treść komunikatu), jeśli jest stałym tekstem.
OKNA = {"MessageBox", "MessageDialog"}


def _moduly_aplikacji():
    """Wszystkie moduły aplikacji poza testami i konftestem."""
    return sorted(p for p in KATALOG.glob("*.py")
                  if not p.name.startswith(("test_", "conftest")))


def _emoji_w(tekst):
    for znak in tekst:
        kod = ord(znak)
        if any(pocz <= kod <= kon for pocz, kon in ZAKRESY_EMOJI):
            return znak
    return None


def _sprawdz_komunikat(tekst, zrodlo):
    """Sprawdza zasady pełnego zdania; raised AssertionError ze źródłem."""
    assert isinstance(tekst, str) and tekst.strip(), (
        "Pusty komunikat w %s" % zrodlo)
    assert "->" not in tekst, "Strzałka w komunikacie (%s)" % zrodlo
    assert "..." not in tekst, "Wielokropek w komunikacie (%s)" % zrodlo
    emoji = _emoji_w(tekst)
    assert emoji is None, "Emoji w komunikacie (%s): %r" % (zrodlo, emoji)
    zdanie = tekst.strip()
    assert zdanie[0].isupper(), (
        "Komunikat bez wielkiej litery na początku (%s): %s" % (zrodlo, zdanie))
    assert zdanie[-1] in ".!?", (
        "Komunikat bez interpunkcji na końcu (%s): %s" % (zrodlo, zdanie))


def _staly_tekst(wyrazenie):
    """Zwraca tekst, jeśli wyrażenie AST to stały łańcuch znaków."""
    if isinstance(wyrazenie, ast.Constant) and isinstance(wyrazenie.value, str):
        return wyrazenie.value
    return None


def test_skan_ast_wywolania_messageboxa():
    """Każdy wywołanie MessageBox/MessageDialog ze stałym tekstem ma pełne zdanie."""
    znalezione = 0
    for plik in _moduly_aplikacji():
        drzewo = ast.parse(plik.read_text(encoding="utf-8"), filename=str(plik))
        for node in ast.walk(drzewo):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if not (isinstance(func, ast.Attribute) and func.attr in OKNA):
                continue
            if not node.args:
                continue
            tekst = _staly_tekst(node.args[0])
            if tekst is None:
                continue  # treść budowana w czasie wykonania
            znalezione += 1
            _sprawdz_komunikat(tekst, "%s:%d" % (plik.name, node.lineno))
    assert znalezione >= 1, "Nie znaleziono żadnego wywołania z tekstem stałym"


def test_skan_ast_podnoszenia_bledow():
    """Każde podniesienie Bledu ze stałym tekstem ma pełne zdanie."""
    znalezione = 0
    for plik in _moduly_aplikacji():
        drzewo = ast.parse(plik.read_text(encoding="utf-8"), filename=str(plik))
        for node in ast.walk(drzewo):
            if not isinstance(node, ast.Raise) or node.exc is None:
                continue
            wywolanie = node.exc
            if not (isinstance(wywolanie, ast.Call) and isinstance(
                    wywolanie.func, ast.Name) and wywolanie.func.id in BLEDY):
                continue
            if not wywolanie.args:
                continue
            tekst = _staly_tekst(wywolanie.args[0])
            if tekst is None:
                continue
            znalezione += 1
            _sprawdz_komunikat(tekst, "%s:%d" % (plik.name, node.lineno))
    assert znalezione >= 5, "Znaleziono podejrzanie mało podnoszeń błędów"


def test_generatory_logiki():
    import logika
    komunikaty = [
        logika.komunikat_bledu(4, "f", "g"),
        logika.komunikat_bledu(0, " ", "A"),
        logika.komunikat_bledu_mowiony(4, " ", "A"),
        logika.opis_trudnych_znakow([]),
        logika.opis_trudnych_znakow([(" ", 2), ("ę", 1)]),
    ]
    for komunikat in komunikaty:
        _sprawdz_komunikat(komunikat, "logika")


def test_opis_trudnych_znakow_statystyki():
    import statystyki
    for pary in ([], [(" ", 2)], [("a", 5), (" ", 3), ("ż", 1)]):
        _sprawdz_komunikat(statystyki.opis_trudnych_znakow(pary),
                           "statystyki.opis_trudnych_znakow")


def test_blad_wlasnych_lekcji():
    import moje_lekcje
    komunikaty = [
        moje_lekcje.blad("", "ala ma kota"),
        moje_lekcje.blad("a|b", "ala ma kota"),
        moje_lekcje.blad("x" * 100, "ala ma kota"),
        moje_lekcje.blad("Moja", "ala", ["Moja"]),
        moje_lekcje.blad("Moja", ""),
        moje_lekcje.blad("Moja", "a" * (moje_lekcje.NAJDLUZSZY_TEKST + 1)),
    ]
    for komunikat in komunikaty:
        assert komunikat is not None
        _sprawdz_komunikat(komunikat, "moje_lekcje.blad")


def test_eksport_zapisz_odmawia_pelnym_zdaniem(tmp_path):
    import eksport
    ok, komunikat = eksport.zapisz([], tmp_path / "wyk.txt", format="pdf")
    assert ok is False
    _sprawdz_komunikat(komunikat, "eksport.zapisz(format=pdf)")
    ok, komunikat = eksport.zapisz([], tmp_path / "wyk.txt", format="txt")
    assert ok is False
    _sprawdz_komunikat(komunikat, "eksport.zapisz(brak wyników)")


def test_kopia_postepow_wczytaj_bledy(tmp_path):
    import kopia_postepow
    # Zły plik jako kopia: BladKopii z pełnym zdaniem.
    brudny = tmp_path / "brudny.zip"
    brudny.write_bytes("to nie kopia".encode("utf-8"))
    with pytest.raises(kopia_postepow.BladKopii) as wyjatki:
        kopia_postepow.wczytaj(brudny)
    _sprawdz_komunikat(str(wyjatki.value), "kopia_postepow.wczytaj")
    # Pusta kopia zip bez znacznika programu: też pełne zdanie.
    import zipfile
    pusta = tmp_path / "pusta.zip"
    with zipfile.ZipFile(pusta, "w") as zip_:
        zip_.writestr("coś.txt", "dane")
    with pytest.raises(kopia_postepow.BladKopii) as wyjatki:
        kopia_postepow.wczytaj(pusta)
    _sprawdz_komunikat(str(wyjatki.value), "kopia_postepow.wczytaj(bez znacznika)")


def test_bledy_tekstow_z_plikow_sa_statyczne_i_pewne(tmp_path):
    """Wszystkie stałe komunikaty BladTekstu zebrane jednym skanem."""
    import teksty_z_plikow
    assert issubclass(teksty_z_plikow.BladTekstu, Exception)
    # Kilka realnych ścieżek błędu, żeby komunikaty powstały runtime.
    brudny = tmp_path / "plik.xyz"
    brudny.write_bytes("ala".encode("utf-8"))
    with pytest.raises(teksty_z_plikow.BladTekstu) as wyjatki:
        teksty_z_plikow.wczytaj(brudny)
    _sprawdz_komunikat(str(wyjatki.value), "teksty_z_plikow")
