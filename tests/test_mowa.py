import mowa


class Wyjscie:
    def __init__(self):
        self.slowa = []

    def output(self, tekst, interrupt=False):
        self.slowa.append((tekst, interrupt))


def test_p8_obiekt_powstaje_raz():
    wyjscie, utworzone = Wyjscie(), []

    def fabryka():
        utworzone.append(1)
        return wyjscie

    m = mowa.Mowca(fabryka)
    assert utworzone == []
    assert m.powiedz("raz") is True
    assert m.powiedz("dwa", przerwij=False) is True
    assert utworzone == [1]
    assert wyjscie.slowa == [("raz", True), ("dwa", False)]


def test_p8_awaria_mowy_nie_rzuca_i_probuje_ponownie():
    proby = []

    def fabryka():
        proby.append(1)
        if len(proby) == 1:
            raise OSError("brak mowy")
        return Wyjscie()

    m = mowa.Mowca(fabryka)
    assert m.powiedz("a") is False
    assert m.powiedz("b") is True
    assert m.powiedz("") is False


class WyjscieZBrajlem(Wyjscie):
    def __init__(self):
        super().__init__()
        self.brajl = []

    def braille(self, tekst):
        self.brajl.append(tekst)


def test_p55_komunikat_idzie_do_mowy_i_na_monitor():
    wyjscie = WyjscieZBrajlem()
    assert mowa.Mowca(lambda: wyjscie).powiedz("Lekcja: F i J.\nWpisz  tekst.")
    assert wyjscie.slowa == [("Lekcja: F i J.\nWpisz  tekst.", True)]
    assert wyjscie.brajl == ["Lekcja: F i J. Wpisz tekst."]


def test_p55_dopowiedzenie_nie_zaslania_ale_po_czasie_stoi_samo(monkeypatch):
    czas = [100.0]
    monkeypatch.setattr(mowa.time, "monotonic", lambda: czas[0])
    wyjscie = WyjscieZBrajlem()
    m = mowa.Mowca(lambda: wyjscie)
    m.powiedz("Lekcja: F i J.")
    m.powiedz("Plik był uszkodzony.", przerwij=False)
    assert wyjscie.brajl[-1] == "Lekcja: F i J. Plik był uszkodzony."
    czas[0] += 30
    m.powiedz("Enter: dalej.", przerwij=False)
    assert wyjscie.brajl[-1] == "Enter: dalej."
    m.powiedz("Koniec tekstu.")
    assert wyjscie.brajl[-1] == "Koniec tekstu."


def test_p55_bez_monitora_i_bez_brajla_mowa_dziala():
    assert mowa.Mowca(Wyjscie).powiedz("a") is True
    wyjscie = WyjscieZBrajlem()
    m = mowa.Mowca(lambda: wyjscie)
    m.na_brajl = False
    assert m.powiedz("sekret") is True
    assert (wyjscie.slowa, wyjscie.brajl) == ([("sekret", True)], [])


def test_mowa_odtwarza_polaczenie_po_awarii():
    proby = []

    class Rozlaczone:
        def output(self, tekst, interrupt=True):
            raise OSError("rozłączono")

    def fabryka():
        proby.append(1)
        return Rozlaczone() if len(proby) == 1 else WyjscieZBrajlem()

    m = mowa.Mowca(fabryka)
    assert m.powiedz("pierwsza próba") is False
    assert m.powiedz("druga próba") is True
    assert len(proby) == 2
