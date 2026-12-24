import unicodedata

import dyktando as d


def test_podzial_na_zdania_kreski_i_limity():
    assert d.podziel_na_fragmenty("Jan idzie do domu. | Kot śpi.") == [
        "Jan idzie do", "domu.", "Kot śpi."]
    assert d.podziel_na_fragmenty("a b c d e", maks_slow=2) == [
        "a b", "c d", "e"]
    assert d.podziel_na_fragmenty("konstantynopolitańczykowianeczka tak",
                                  maks_znakow=10) == [
        "konstantynopolitańczykowianeczka", "tak"]
    assert d.podziel_na_fragmenty("") == []
    assert d.podziel_na_fragmenty(" | | ") == []
    assert d.podziel_na_fragmenty(None) == []


def test_zaden_fragment_lekcji_nie_gubi_slow():
    from lekcje import LEKCJE
    for _, tekst in LEKCJE:
        slowa = [s for s in tekst.split() if s != "|"]
        z_fragmentow = " ".join(d.podziel_na_fragmenty(tekst)).split()
        assert "".join(z_fragmentow) == "".join(slowa).replace("|", "")


def test_porownanie_slowami():
    w = d.porownaj("ala ma kota", "ala ma kota")
    assert (w["zgodne"], w["slowa"], w["celnosc"], w["roznice"]) == (
        3, 3, 100.0, [])
    w = d.porownaj("ala kota", "ala ma kota")
    assert (w["zgodne"], w["celnosc"], w["roznice"]) == (2, 66.7, [("ma", "")])
    assert d.porownaj("ala mam kota", "ala ma kota")["roznice"] == [
        ("ma", "mam")]
    assert d.porownaj("", "ala")["celnosc"] == 0.0
    assert d.porownaj("", "")["celnosc"] == 0.0


def test_opcje_wielkosci_i_interpunkcji():
    assert d.porownaj("jan śpi", "Jan śpi.")["celnosc"] == 0.0
    assert d.porownaj("jan śpi", "Jan śpi.", True, True)["celnosc"] == 100.0


def test_znaki_zlozone_nie_sa_bledem():
    rozlozone = unicodedata.normalize("NFD", "żółć")
    assert d.porownaj(rozlozone, "żółć")["celnosc"] == 100.0


def test_opis_roznicy_nazywa_znaki():
    opis = d.opis_roznicy("może", "morze")
    assert "miało być z z kropką, jest r" in opis
    assert "brakuje: a" in d.opis_roznicy("kota", "kot")
    assert "za dużo: kropka" in d.opis_roznicy("kot", "kot.")
    assert d.opis_roznicy("ma", "") == "Pominięte słowo: ma."
    assert d.opis_roznicy("", "ma") == "Dodatkowe słowo: ma."


def test_przebieg_dyktanda():
    dyk = d.Dyktando("Jan śpi. | Kot je.")
    assert (dyk.numer, len(dyk.fragmenty), dyk.skonczone) == (1, 2, False)
    assert dyk.do_mowy() == "Jan z dużej litery, śpi, kropka"
    assert dyk.literuj().startswith("duże j, a, n, spacja")
    assert dyk.odpowiedz("   ") is None and dyk.numer == 1
    assert dyk.powtorz() == dyk.do_mowy() and dyk.powtorki == 1
    assert dyk.odpowiedz("Jan śpi.")["celnosc"] == 100.0
    assert dyk.odpowiedz("Kot ja.")["celnosc"] == 50.0
    assert dyk.skonczone and dyk.fragment() == "" and dyk.numer == 2
    assert dyk.odpowiedz("jeszcze") is None
    dyk.powtorz()
    assert dyk.powtorki == 1
    wynik = dyk.wynik()
    assert (wynik["zgodne"], wynik["slowa"], wynik["celnosc"]) == (3, 4, 75.0)
    opis = dyk.opis_wyniku()
    assert opis.startswith("Dyktando: dobrze 3 z 4 słów, celność 75%.")
    assert "miało być e, jest a" in opis


def test_dlugie_cyfry_czytane_pojedynczo():
    assert d.Dyktando("1234567890").do_mowy() == "1, 2, 3, 4, 5, 6, 7, 8, 9, 0"
    assert d.Dyktando("2026").do_mowy() == "2026"


def test_wiele_roznic_jest_skracanych():
    dyk = d.Dyktando("a b c d e f g", maks_slow=10)
    dyk.odpowiedz("1 2 3 4 5 6 7")
    assert dyk.opis_wyniku(maks_roznic=2).split("\n")[-1] == (
        "Pozostałych różnic: 5.")


def test_wpis_historii():
    dyk = d.Dyktando("żaba je.")
    dyk.odpowiedz("zaba je")
    wpis = dyk.wpis_historii("Zdania", 30)
    assert wpis["tryb"] == "dyktando" and wpis["lekcja"] == "Zdania"
    assert wpis["bledy_znaki"] == {"ż": 1, ".": 1} and wpis["bledy"] == 2
    assert wpis["znaki"] == 7 and wpis["znaki_na_minute"] == 14.0
    assert dyk.wpis_historii("x", 0)["znaki_na_minute"] == 0.0
    import statystyki
    assert statystyki.poprawne_wpisy([wpis])[0]["bledy_znaki"] == {
        "ż": 1, ".": 1}


def test_wpis_historii_respektuje_opcje():
    dyk = d.Dyktando("Kot.", ignoruj_wielkosc=True, ignoruj_interpunkcje=True)
    dyk.odpowiedz("kot")
    wpis = dyk.wpis_historii("x", 10)
    assert wpis["bledy"] == 0 and wpis["celnosc"] == 100.0


def test_zbitki_w_wyniku_czytane_po_literach():
    assert d.opis_roznicy("ddd", "abc").startswith(
        "Słowo d d d, wpisano a b c, znak 1:")
    assert d.opis_roznicy("fj", "") == "Pominięte słowo: f j."
    assert d.opis_roznicy("", "kkk") == "Dodatkowe słowo: k k k."
    assert d.opis_roznicy("może", "morze").startswith(
        "Słowo może, wpisano morze,")


def test_roznica_na_koncu_bez_zbednych_slow():
    assert d.opis_roznicy("kot", "kot.") == (
        "Słowo kot, wpisano kot., za dużo: kropka.")
    assert d.opis_roznicy("kota", "kot") == (
        "Słowo kota, wpisano kot, brakuje: a.")
