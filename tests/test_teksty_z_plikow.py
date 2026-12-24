"""Testy tekstów z plików: czytanie, podział, zakładki i okno fragmentów."""

import zipfile

import pytest
import wx

import tekst_z_pliku_okno as okienko
import teksty_z_plikow as tp

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
MC = 'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"'
DLUGI = " ".join("Zdanie numer {} jest tutaj.".format(i) for i in range(30))


def docx(sciezka, cialo):
    with zipfile.ZipFile(sciezka, "w") as z:
        z.writestr("word/document.xml",
                   "<w:document {} {}><w:body>{}</w:body></w:document>".format(
                       W, MC, cialo))
    return sciezka


@pytest.fixture
def app():
    return wx.App.Get() or wx.App(False)


@pytest.fixture
def plik(tmp_path):
    sciezka = tmp_path / "ksiazka.txt"
    sciezka.write_text(DLUGI, encoding="utf-8")
    return sciezka


@pytest.mark.parametrize("kodowanie",
                         ["utf-8", "utf-8-sig", "cp1250", "utf-16"])
def test_polskie_znaki_w_kazdym_kodowaniu_notatnika(tmp_path, kodowanie):
    sciezka = tmp_path / "a.txt"
    sciezka.write_bytes("Zażółć gęślą jaźń.".encode(kodowanie))
    assert tp.wczytaj(sciezka) == "Zażółć gęślą jaźń."


def test_docx_akapity_bez_skreslen_i_powtorek(tmp_path):
    cialo = (
        "<w:p><w:r><w:t>Pierw</w:t></w:r><w:r><w:t>szy.</w:t></w:r></w:p>"
        "<w:p><w:del><w:r><w:delText>usunięte</w:delText></w:r></w:del>"
        "<w:r><w:t>Drugi</w:t><w:tab/><w:t>akapit.</w:t></w:r></w:p>"
        "<mc:AlternateContent><mc:Choice><w:p><w:r><w:t>Ramka.</w:t></w:r>"
        "</w:p></mc:Choice><mc:Fallback><w:p><w:r><w:t>Ramka.</w:t></w:r>"
        "</w:p></mc:Fallback></mc:AlternateContent>")
    tekst = tp.wczytaj(docx(tmp_path / "a.docx", cialo))
    assert tekst == "Pierwszy.\nDrugi akapit.\nRamka."


@pytest.mark.parametrize("nazwa,dane", [
    ("a.pdf", b"tekst"),
    ("a.txt", b"MZ\x00\x01"),
    ("a.docx", b"to nie zip"),
    ("brak.txt", None),
])
def test_zly_plik_daje_czytelny_blad(tmp_path, nazwa, dane):
    sciezka = tmp_path / nazwa
    if dane is not None:
        sciezka.write_bytes(dane)
    with pytest.raises(tp.BladTekstu) as blad:
        tp.wczytaj(sciezka)
    assert str(blad.value).endswith(".")


def test_za_duzy_plik(tmp_path, monkeypatch):
    monkeypatch.setattr(tp, "NAJWIECEJ_BAJTOW", 3)
    sciezka = tmp_path / "a.txt"
    sciezka.write_text("abcd", encoding="utf-8")
    with pytest.raises(tp.BladTekstu):
        tp.wczytaj(sciezka)


def test_podzial_na_koncach_zdan_bez_gubienia_slow():
    fragmenty = tp.podziel(DLUGI, 100)
    assert all(len(f) <= 100 and f.endswith(".") for f in fragmenty)
    assert " ".join(fragmenty) == DLUGI


def test_bardzo_dlugie_slowo_i_puste_linie():
    assert tp.podziel("\n\n   \n") == []
    fragmenty = tp.podziel("a" * 130, 50)
    assert [len(f) for f in fragmenty] == [50, 50, 30]


def test_znaki_spoza_klawiatury_sa_zamieniane():
    assert tp.podziel("„Tak” – rzekł…") == ['"Tak" - rzekł...']


def test_zakladka_przetrwa_zmiane_dlugosci_fragmentu(tmp_path, plik):
    sesja = tp.otworz(plik, tmp_path / "dane", 100)
    assert sesja.indeks == 0
    assert sesja.zalicz() and sesja.zalicz()
    przepisane = tp.Zakladki(tmp_path / "dane").przepisane(sesja.klucz)
    krotsze = tp.otworz(plik, tmp_path / "dane", 60)
    assert krotsze.klucz == sesja.klucz
    przed = "".join(krotsze.fragmenty[:krotsze.indeks]).replace(" ", "")
    assert len(przed) <= przepisane
    assert len(przed) + len(krotsze.tekst.replace(" ", "")) > przepisane


def test_przeskok_nie_zalicza_opuszczonych(tmp_path, plik):
    sesja = tp.otworz(plik, tmp_path, 100)
    sesja.indeks = 3
    sesja.zalicz()
    assert tp.otworz(plik, tmp_path, 100).indeks == 0


def test_powrot_do_starego_nie_cofa_zakladki(tmp_path, plik):
    sesja = tp.otworz(plik, tmp_path, 100)
    sesja.zalicz()
    sesja.zalicz()
    sesja.indeks = 0
    sesja.zalicz()
    assert tp.otworz(plik, tmp_path, 100).indeks == 2


def test_ostatni_fragment(tmp_path, plik):
    sesja = tp.otworz(plik, tmp_path, 100)
    while sesja.zalicz():
        pass
    assert sesja.zrobione() == len(sesja.fragmenty)
    assert tp.otworz(plik, tmp_path, 100).indeks == len(sesja.fragmenty) - 1


@pytest.mark.parametrize("smieci", [
    b"\xff\xfe\x00", b"[1, 2]", b'{"a": 5}', b'{"a": {"przepisane": "x"}}',
    b"[" * 100000,
])
def test_uszkodzone_zakladki_nie_wywalaja(tmp_path, plik, smieci):
    (tmp_path / tp.PLIK_ZAKLADEK).write_bytes(smieci)
    assert tp.Zakladki(tmp_path).ostatni_plik() is None
    sesja = tp.otworz(plik, tmp_path, 100)
    assert sesja.indeks == 0
    sesja.zalicz()
    assert tp.Zakladki(tmp_path).ostatni_plik() == plik


def test_okno_zaczyna_na_pierwszym_nieprzepisanym(app, tmp_path, plik):
    sesja = tp.otworz(plik, tmp_path, 100)
    sesja.zalicz()
    with okienko.OknoFragmentow(None, sesja) as okno:
        assert okno.lista.GetSelection() == 1
        assert okno.lista.GetString(0).startswith(
            "1 z {}, zrobiony. ".format(len(sesja.fragmenty)))
        assert "zrobiony" not in okno.lista.GetString(1)
        okno.lista.SetSelection(4)
        okno.wybierz()
    assert sesja.indeks == 4


def test_wybierz_fragment_od_pliku_do_sesji(app, tmp_path, plik):
    pytane = []

    def wybierz(rodzic, poprzedni):
        pytane.append(poprzedni)
        return str(plik)

    sesja = okienko.wybierz_fragment(None, tmp_path, wybierz=wybierz,
                                     pokaz=lambda okno: wx.ID_OK)
    sesja.zalicz()
    assert okienko.wybierz_fragment(None, tmp_path, wybierz=wybierz,
                                    pokaz=lambda okno: wx.ID_CANCEL) is None
    assert pytane == [None, plik]


def test_rezygnacja_i_zly_plik(app, tmp_path):
    komunikaty = []
    powiadom = lambda rodzic, tekst: komunikaty.append(tekst)
    assert okienko.wybierz_fragment(
        None, tmp_path, wybierz=lambda r, p: None, powiadom=powiadom) is None
    pusty = tmp_path / "pusty.txt"
    pusty.write_text("", encoding="utf-8")
    assert okienko.wybierz_fragment(
        None, tmp_path, wybierz=lambda r, p: str(pusty),
        powiadom=powiadom) is None
    assert komunikaty == ["W tym pliku nie ma tekstu do przepisania."]
