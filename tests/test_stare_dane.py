"""K41: dane zapisane dzisiejszym programem czytane przez program po kolejce.

Wzory mają format programu z 22.12 (przed kolejką), więc test nie zależy od
starej wersji. Bez okien na ekranie, mowy i dźwięku. Inny folder programu:
zmienna KOPIA. Testy okna czekają na całą kolejkę (@po_kolejce); wady z
RAPORT-PRZEGLAD.md, dział "Stare dane", naprawiło P53.
"""

import collections
import datetime as dt
import json
import os
import sys

import pytest

if os.environ.get("KOPIA"):
    sys.path.insert(0, os.environ["KOPIA"])

import wx  # noqa: E402

import dzwieki  # noqa: E402
import lekcje  # noqa: E402
import logika  # noqa: E402
import menu  # noqa: E402
import moje_lekcje  # noqa: E402
import motyw  # noqa: E402
import okno as m  # noqa: E402
import osiagniecia  # noqa: E402
import plan_nauki  # noqa: E402

# Okno sprawdzamy dopiero, gdy program ma już całą kolejkę.
po_kolejce = pytest.mark.skipif(
    not all(hasattr(m.GlowneOkno, pozycja[2])
            for _, pozycje in menu.MENU for pozycja in pozycje if pozycja),
    reason="kolejka jeszcze nie jest cała w tym folderze")


# Dzisiejsze lekcje: nazwa i długość. Sześć pierwszych zmienia nazwę albo
# tekst po kolejce.
LEKCJE_DZIS = [
    ("Cyfry po trzycyfrowo", 43), ("Znoski w słowach", 50),
    ("Znoski i kreski razem", 47), ("Znaki interpunkcyjne", 50),
    ("Najczęstsze polskie słowa", 49), ("Krótkie słowa", 37),
    ("Rząd podstawowy", 75), ("Górny rząd", 65),
]
USTAWIENIA_DZIS = {
    "ostatnia_lekcja": 3, "ostatnia_lekcja_nazwa": "",
    "ignoruj_wielkosc": True, "dzwieki": True, "dzwieki_kazdy_znak": False,
    "mowa": True, "oglaszanie": "bledy", "domyslny_tryb": 0,
    "motyw": "zolty", "skala": 150, "cel_minut": 20,
    "pierwsze_kroki": True,
}
MOJE_DZIS = [("Imiona", "Ala Ola Ela"), ("Miasta", "Łódź Gdańsk")]
MOJE_BAJTY = "".join("{}|{}\r\n".format(*p) for p in MOJE_DZIS).encode()
REKORDY_DZIS = {nazwa: [97.0, 120.0] for nazwa, _ in LEKCJE_DZIS}
DNI = 30


def historia_dzis():
    wpisy = []
    for i in range(DNI):
        nazwa, dlugosc = LEKCJE_DZIS[i % len(LEKCJE_DZIS)]
        data = dt.datetime(2026, 11, 20, 18, 0) + dt.timedelta(days=i)
        wpisy.append({
            "data": data.isoformat(timespec="seconds"), "lekcja": nazwa,
            "tryb": "lekcja", "czas_s": 40.0, "znaki": dlugosc, "bledy": 3,
            "bledy_znaki": {"ż": 2, "f": 1}, "celnosc": 97.0,
            "znaki_na_minute": 120.0})
    return wpisy


def bajty(dane):
    return json.dumps(dane, ensure_ascii=False).encode()


def bajty_jsonl(wpisy):
    return b"".join(bajty(w) + b"\r\n" for w in wpisy)


PLIKI = {
    "ustawienia.json": bajty(USTAWIENIA_DZIS),
    "wyniki.json": bajty(REKORDY_DZIS),
    "wyniki.jsonl": bajty_jsonl(historia_dzis()),
    "postepy.jsonl": bajty_jsonl(historia_dzis()),
    "moje_lekcje.txt": MOJE_BAJTY,
}


class Mowca:
    def powiedz(self, tekst, przerwij=True):
        MOWA.append(tekst)

    def glos_windows(self):
        return None

    def odswiez(self):
        pass


MOWA = []


@pytest.fixture(autouse=True)
def dane(tmp_path, monkeypatch):
    app = wx.App.Get() or wx.App()
    poprzednie = list(lekcje.LEKCJE)
    logika.ustaw_katalog_danych(tmp_path)
    monkeypatch.setattr(dzwieki, "WYCISZ", True, raising=False)
    monkeypatch.setattr(m, "MOWIE", True, raising=False)
    monkeypatch.setattr(m, "Mowca", Mowca, raising=False)
    monkeypatch.setattr(motyw, "kontrast_windows", lambda: False)
    monkeypatch.setattr(wx.Frame, "Show", lambda s, show=True: False)
    monkeypatch.setattr(wx.Dialog, "Show", lambda s, show=True: False)
    for klasa in (wx.Dialog, wx.MessageDialog, wx.FileDialog,
                  wx.TextEntryDialog):
        monkeypatch.setattr(klasa, "ShowModal", lambda d: wx.ID_CANCEL)
    monkeypatch.setattr(wx, "MessageBox", lambda *a, **k: wx.OK)
    for nazwa, tresc in PLIKI.items():
        (tmp_path / nazwa).write_bytes(tresc)
    MOWA.clear()
    yield tmp_path
    for okno in wx.GetTopLevelWindows():
        okno.Destroy()
    app.ProcessPendingEvents()
    lekcje.LEKCJE[:] = poprzednie  # własne lekcje dopisują się do listy
    logika.ustaw_katalog_danych(None)


def slychac_o_uszkodzeniu():
    return any("uszkodz" in tekst.lower() for tekst in MOWA)


def ma_kopie(katalog, nazwa, tresc):
    return any(p.name != nazwa and p.is_file() and p.read_bytes() == tresc
               for p in katalog.rglob("*"))


def dopisz_lekcje(okno):
    """Przepisuje bieżącą lekcję do końca, tak jak człowiek."""
    for znak in okno.aktualny_wzor:
        okno.wejscie.AppendText(znak)


# 1. Zwykłe dane z dzisiaj

def test_zaliczone_lekcje_nie_gina_po_zmianie_nazw_i_tekstow():
    zaliczone = plan_nauki.zaliczone(logika.wczytaj_historie(), lekcje.LEKCJE)
    assert len(zaliczone) == len(LEKCJE_DZIS)


def test_rekordy_seria_i_trudne_znaki():
    assert logika.wczytaj_wyniki() == {
        n: tuple(w) for n, w in REKORDY_DZIS.items()}
    historia = logika.wczytaj_historie()
    assert len(historia) == DNI
    assert osiagniecia.najdluzsza_seria(historia) == DNI
    bledy = collections.Counter()
    for wpis in historia:
        bledy.update(wpis["bledy_znaki"])
    assert bledy == {"ż": 2 * DNI, "f": DNI}


def test_wlasne_lekcje_bez_zmian(dane):
    assert moje_lekcje.wczytaj(dane / "moje_lekcje.txt") == MOJE_DZIS


@po_kolejce
def test_start_okna_niczego_nie_gubi(dane):
    m.GlowneOkno()
    for nazwa, tresc in PLIKI.items():
        if nazwa not in ("ustawienia.json", "wyniki.json"):
            assert (dane / nazwa).read_bytes() == tresc, nazwa
    # Rekord przechodzi pod nową nazwę lekcji, wartości zostają te same.
    assert json.loads((dane / "wyniki.json").read_text(encoding="utf-8")) == {
        plan_nauki.DAWNE_NAZWY.get(nazwa, nazwa): wynik
        for nazwa, wynik in REKORDY_DZIS.items()}
    po = json.loads((dane / "ustawienia.json").read_text(encoding="utf-8"))
    for klucz, wartosc in USTAWIENIA_DZIS.items():
        if not klucz.startswith("ostatnia_lekcja"):
            assert po[klucz] == wartosc, klucz
    assert [n for n, _ in lekcje.LEKCJE[-2:]] == ["Imiona", "Miasta"]


@po_kolejce
def test_start_na_tej_samej_lekcji_co_przed_aktualizacja():
    okno = m.GlowneOkno()
    nazwa = okno.wybor.GetStringSelection()
    # Numer 3 to dziś "Cyfry i interpunkcja w zdaniach", a ostatnio ćwiczona
    # według historii to ostatni wpis.
    assert nazwa in ("Cyfry i interpunkcja w zdaniach",
                     historia_dzis()[-1]["lekcja"])


# 2. Pliki uszkodzone i nietypowe

OSTATNIA = bajty_jsonl(historia_dzis()).rstrip(b"\r\n")
USZKODZENIA = {
    "ucięty": lambda t: t[:len(t) // 2],
    "pusty": lambda t: b"",
}


@po_kolejce
@pytest.mark.parametrize("nazwa", sorted(PLIKI))
@pytest.mark.parametrize("jak", sorted(USZKODZENIA))
def test_program_startuje_z_uszkodzonym_plikiem(dane, nazwa, jak):
    (dane / nazwa).write_bytes(USZKODZENIA[jak](PLIKI[nazwa]))
    okno = m.GlowneOkno()
    dopisz_lekcje(okno)
    assert okno.komunikat_pole.GetValue()


@po_kolejce
@pytest.mark.parametrize("nazwa", ["ustawienia.json", "wyniki.json"])
def test_o_uszkodzonym_pliku_slychac(dane, nazwa):
    (dane / nazwa).write_bytes(USZKODZENIA["ucięty"](PLIKI[nazwa]))
    m.GlowneOkno()
    assert slychac_o_uszkodzeniu()


@po_kolejce
@pytest.mark.parametrize("nazwa", ["ustawienia.json", "wyniki.json"])
def test_uszkodzony_plik_zostaje_w_kopii(dane, nazwa):
    tresc = USZKODZENIA["ucięty"](PLIKI[nazwa])
    (dane / nazwa).write_bytes(tresc)
    okno = m.GlowneOkno()
    dopisz_lekcje(okno)
    assert ma_kopie(dane, nazwa, tresc)


@po_kolejce
def test_po_ucietej_historii_nowy_wynik_sie_zapisuje(dane):
    (dane / "wyniki.jsonl").write_bytes(OSTATNIA[:-20])
    assert len(logika.wczytaj_historie()) == DNI - 1
    logika.dodaj_rekord_historii({"lekcja": "Górny rząd", "celnosc": 100.0})
    assert len(logika.wczytaj_historie()) == DNI


def test_uciete_wlasne_lekcje_nie_zamieniaja_liter(dane):
    plik = dane / "moje_lekcje.txt"
    tresc = "Miasta|Łódź Gdańsk\r\nRzeki|Łaba".encode()
    plik.write_bytes(tresc[:-4])  # w środku litery Ł
    assert moje_lekcje.wczytaj(plik)[0] == MOJE_DZIS[1]


@po_kolejce
@pytest.mark.parametrize("nazwa", sorted(PLIKI))
def test_plik_z_bom_czyta_sie_w_calosci(dane, nazwa):
    (dane / nazwa).write_bytes(b"\xef\xbb\xbf" + PLIKI[nazwa])
    assert logika.wczytaj_ustawienia()["skala"] == 150
    assert len(logika.wczytaj_wyniki()) == len(REKORDY_DZIS)
    assert len(logika.wczytaj_historie()) == DNI
    assert moje_lekcje.wczytaj(dane / "moje_lekcje.txt") == MOJE_DZIS
    m.GlowneOkno()


@po_kolejce
def test_nieznane_pole_zostaje_w_ustawieniach(dane):
    (dane / "ustawienia.json").write_bytes(
        bajty(dict(USTAWIENIA_DZIS, z_przyszlosci=[1, 2])))
    m.GlowneOkno()
    po = json.loads((dane / "ustawienia.json").read_text(encoding="utf-8"))
    assert po["z_przyszlosci"] == [1, 2] and po["skala"] == 150


@po_kolejce
def test_ustawienie_spoza_listy_nie_rusza_pozostalych(dane):
    (dane / "ustawienia.json").write_bytes(
        bajty(dict(USTAWIENIA_DZIS, motyw="różowy")))
    m.GlowneOkno()
    u = logika.wczytaj_ustawienia()
    assert u["motyw"] == "systemowy"
    assert u["skala"] == 150 and u["cel_minut"] == 20


@po_kolejce
def test_o_zlym_ustawieniu_slychac(dane):
    (dane / "ustawienia.json").write_bytes(
        bajty(dict(USTAWIENIA_DZIS, motyw="różowy")))
    m.GlowneOkno()
    assert any("ustawie" in tekst.lower() for tekst in MOWA)


# 3. Droga powrotna: to, co zapisuje nowa wersja, przeczyta dzisiejsza

@po_kolejce
def test_nowe_pliki_maja_dzisiejszy_ksztalt(dane):
    okno = m.GlowneOkno()
    dopisz_lekcje(okno)
    for plik in dane.iterdir():
        if plik.suffix in (".json", ".jsonl"):
            # Dzisiejsza wersja czyta utf-8 bez BOM.
            assert not plik.read_bytes().startswith(b"\xef\xbb\xbf"), plik
    u = json.loads((dane / "ustawienia.json").read_text(encoding="utf-8"))
    for klucz, wartosc in USTAWIENIA_DZIS.items():
        assert type(u[klucz]) is type(wartosc), klucz
    rekordy = json.loads((dane / "wyniki.json").read_text(encoding="utf-8"))
    assert all(len(w) == 2 for w in rekordy.values())
    for nazwa in ("wyniki.jsonl", "postepy.jsonl"):
        linie = (dane / nazwa).read_text(encoding="utf-8").splitlines()
        assert len(linie) == DNI + 1
        ostatni = json.loads(linie[-1])
        assert {"data", "lekcja", "celnosc", "znaki_na_minute",
                "bledy_znaki"} <= set(ostatni)
