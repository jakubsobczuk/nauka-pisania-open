import pytest
import mowa_publiczna as m
import wariant_publiczny


class Wyjscie:
    def __init__(self, aktywny=True):
        self.czy_aktywny = aktywny
        self.slowa = []
        self.brajl = []
    def aktywny(self):
        return self.czy_aktywny
    def output(self, tekst, interrupt=False):
        self.slowa.append((tekst, interrupt))
    def braille(self, tekst):
        self.brajl.append(tekst)


def test_nvda_mowa_i_brajl():
    n, s = Wyjscie(), Wyjscie()
    p = m.PublicznaMowa(lambda: n, lambda: s, lambda: True)
    p.output("lekcja", interrupt=True)
    p.braille("lekcja")
    assert n.slowa == [("lekcja", True)]
    assert n.brajl == ["lekcja"]
    assert s.slowa == []


def test_sapi_i_powrot_nvda():
    n, s = Wyjscie(False), Wyjscie()
    p = m.PublicznaMowa(lambda: n, lambda: s, lambda: True)
    p.output("lekcja")
    p.braille("lekcja")
    assert n.brajl == []
    assert s.slowa == [("lekcja", False)]
    n.czy_aktywny = True
    p.output("powrót", interrupt=True)
    assert n.slowa == [("powrót", True)]
    assert s.slowa[-1] == ("", True)


def test_sapi_gdy_nie_ma_dll():
    def brak():
        raise OSError("DLL")
    s = Wyjscie()
    p = m.PublicznaMowa(brak, lambda: s, lambda: True)
    p.output("tekst")
    assert s.slowa == [("tekst", False)]


def test_blokada_ekranu():
    n, s = Wyjscie(), Wyjscie()
    p = m.PublicznaMowa(lambda: n, lambda: s, lambda: False)
    with pytest.raises(RuntimeError):
        p.output("prywatny tekst")
    p.braille("prywatny tekst")
    assert not (n.slowa or n.brajl or s.slowa)


def test_sapi_asynchroniczne_nie_xml():
    class Glos:
        wywolania = []
        def Speak(self, text, flags):
            self.wywolania.append((text, flags))
    g = Glos()
    m.SAPI(g).output("<tekst>", interrupt=True)
    assert g.wywolania == [("<tekst>", 19)]


def test_publiczny_tylko_znacznik_w_exe(tmp_path, monkeypatch):
    monkeypatch.setattr(wariant_publiczny.sys, "frozen", True, raising=False)
    monkeypatch.setattr(wariant_publiczny.sys, "_MEIPASS", str(tmp_path), raising=False)
    assert not wariant_publiczny.aktywny()
    (tmp_path / "publiczny.flag").write_text("public")
    assert wariant_publiczny.aktywny()
    monkeypatch.setattr(wariant_publiczny.sys, "frozen", False)
    assert not wariant_publiczny.aktywny()
