"""Testy planu na dziś i okna "Co dalej?". Okno nie jest pokazywane."""

from datetime import date

import pytest
import wx

import lekcje
import plan_nauki
import plan_okno

DZIS = date(2026, 12, 22)
LEKCJE = [("Pierwsza", "asdf jkl"), ("Druga", "qwer uiop"),
          ("Trzecia", "zxcv nm")]


def wpis(lekcja, celnosc=100, predkosc=80, dzien=21, **inne):
    return dict({"data": "2026-12-{:02}T10:00:00".format(dzien),
                 "lekcja": lekcja, "celnosc": celnosc,
                 "znaki_na_minute": predkosc, "czas_s": 60}, **inne)


def tytuly(historia):
    return [k.tytul for k in plan_nauki.plan(historia, LEKCJE, DZIS)]


def test_bez_historii_zaczyna_od_pierwszej_lekcji():
    assert tytuly([]) == ["Pierwsza lekcja: Pierwsza"]


def test_bez_lekcji_nie_ma_planu():
    assert plan_nauki.plan([wpis("Druga")], [], DZIS) == []


def test_po_zaliczeniu_nastepna_lekcja_z_rozgrzewka():
    assert tytuly([wpis("Pierwsza")]) == [
        "Rozgrzewka: Pierwsza", "Następna lekcja: Druga"]


def test_cwiczenie_dzisiaj_znosi_rozgrzewke():
    assert tytuly([wpis("Pierwsza", dzien=22)]) == ["Następna lekcja: Druga"]


@pytest.mark.parametrize("celnosc, tytul", [
    (70, "Jeszcze raz: Druga"), (92, "Dokończ: Druga")])
def test_slaby_wynik_wraca_do_tej_samej_lekcji(celnosc, tytul):
    historia = [wpis("Pierwsza"), wpis("Druga", celnosc, dzien=22)]
    kroki = plan_nauki.plan(historia, LEKCJE, DZIS)
    assert kroki[-1].tytul == tytul
    assert "{}%".format(celnosc) in kroki[-1].powod


def test_zaliczona_wczesniej_lekcja_nie_wraca_po_slabszej_probie():
    historia = [wpis("Pierwsza"), wpis("Pierwsza", 50, dzien=22)]
    assert tytuly(historia) == ["Następna lekcja: Druga"]


def test_po_ostatniej_wraca_do_pominietej():
    historia = [wpis("Pierwsza", dzien=22), wpis("Trzecia", dzien=22)]
    assert tytuly(historia) == ["Następna lekcja: Druga"]


def test_wszystkie_zaliczone_proponuje_najwolniejsza():
    historia = [wpis("Pierwsza", predkosc=90, dzien=22),
                wpis("Druga", predkosc=40, dzien=22),
                wpis("Trzecia", predkosc=70, dzien=22)]
    kroki = plan_nauki.plan(historia, LEKCJE, DZIS)
    assert [k.tytul for k in kroki] == ["Popraw tempo: Druga"]
    assert "40" in kroki[0].powod


def test_wklejony_tekst_nie_zalicza_lekcji():
    historia = [wpis("Pierwsza", wklejony=True)]
    assert plan_nauki.zaliczone(historia, LEKCJE) == set()


def test_smieci_w_historii_nie_przeszkadzaja():
    historia = [None, 7, {}, {"lekcja": ["x"]}, wpis("Nieznana"),
                wpis("Pierwsza", float("nan"))]
    assert tytuly(historia) == ["Pierwsza lekcja: Pierwsza"]


def test_trudne_znaki_sa_osobnym_krokiem_przed_lekcja():
    historia = [wpis("Pierwsza", 80, dzien=22, bledy_znaki={"a": 4})]
    kroki = plan_nauki.plan(historia, LEKCJE, DZIS)
    assert [k.rodzaj for k in kroki] == ["trening", "lekcja"]
    assert kroki[0].lekcja is None
    assert kroki[0].tytul.startswith("Trudne znaki: ")


def test_opis_postepu_bez_historii():
    assert plan_nauki.opis_postepu([], LEKCJE, DZIS) == (
        "Zaliczone lekcje: 0 z 3.\n"
        "Dzisiaj: jeszcze bez ćwiczeń. Cel: 15 minut.")


def test_opis_postepu_liczy_czas_i_dni():
    historia = [wpis("Pierwsza", dzien=21),
                wpis("Druga", dzien=22, czas_s=125)]
    opis = plan_nauki.opis_postepu(historia, LEKCJE, DZIS)
    assert "Zaliczone lekcje: 2 z 3." in opis
    assert "2 minuty 5 sekund. Cel: 15 minut." in opis
    assert "Dni z rzędu: 2." in opis


def test_postep_poziomow_w_kolejnosci_kursu():
    poziomy = {"Pierwsza": "1. Łatwe", "Druga": "1. Łatwe", "Trzecia": "2. Trudne"}
    assert plan_nauki.postep_poziomow(
        [wpis("Druga"), wpis("Trzecia", celnosc=80)], LEKCJE,
        lambda nazwa: (poziomy[nazwa], "")) == {
            "1. Łatwe": "1. Łatwe: zaliczone 1 z 2.",
            "2. Trudne": "2. Trudne: zaliczone 0 z 1."}


@pytest.mark.parametrize("dawna, nowa", [
    ("Domknięcia: końcówki -ka", "Końcówki: -ka"),
    ("Domknięcia: czasowniki", "Końcówki: czasowniki"),
    ("W klubie: sala", "W klubie sportowym: sala"),
    ("W klubie sportowym: sala", None), ("Moja lekcja", None)])
def test_lekcja_o_zmienionej_nazwie(dawna, nowa):
    assert plan_nauki.nowa_nazwa(dawna) == nowa


def test_zmienione_nazwy_wskazuja_istniejace_lekcje():
    nazwy = {nazwa for nazwa, _ in lekcje.LEKCJE_PROGRAMU}
    tematy = {nazwa.partition(": ")[0] for nazwa in nazwy}
    assert set(plan_nauki.DAWNE_NAZWY.values()) <= nazwy
    assert set(plan_nauki.DAWNE_TEMATY.values()) <= tematy
    assert not nazwy & set(plan_nauki.DAWNE_NAZWY)
    assert not tematy & set(plan_nauki.DAWNE_TEMATY)


def test_opis_postepu_po_osiagnieciu_celu():
    historia = [wpis("Pierwsza", dzien=22, czas_s=120)]
    opis = plan_nauki.opis_postepu(historia, LEKCJE, DZIS, cel_minut=2)
    assert "Cel na dzisiaj osiągnięty: 2 minuty." in opis


@pytest.fixture
def ramka():
    app = wx.App.Get() or wx.App()
    okno = wx.Frame(None)
    yield okno
    okno.Destroy()
    app.ProcessPendingEvents()


def buduj(ramka, historia):
    return plan_okno.OknoPlanu(
        ramka, plan_nauki.plan(historia, LEKCJE, DZIS),
        plan_nauki.opis_postepu(historia, LEKCJE, DZIS))


def test_okno_ma_numerowane_kroki_i_zaznacza_pierwszy(ramka):
    okno = buduj(ramka, [wpis("Pierwsza")])
    assert okno.lista.GetStrings()[0].startswith("1. Rozgrzewka: Pierwsza. ")
    assert okno.lista.GetStrings()[1].startswith("2. Następna lekcja: Druga. ")
    assert okno.lista.GetSelection() == 0
    assert okno.wybrany is None
    okno.Destroy()


def test_okno_zwraca_wybrany_krok(ramka):
    okno = buduj(ramka, [wpis("Pierwsza")])
    okno.lista.SetSelection(1)
    okno.zacznij()
    assert okno.wybrany.lekcja == "Druga"
    okno.Destroy()


def test_okno_bez_krokow_nie_pozwala_zaczac(ramka):
    okno = plan_okno.OknoPlanu(ramka, [], "")
    assert not okno.zacznij_btn.IsEnabled()
    okno.zacznij()
    assert okno.wybrany is None
    okno.Destroy()


def test_jeden_znak_w_trybie_na_czas_nie_zalicza():
    historia = [wpis("Pierwsza", znaki=1, tryb="czas")]
    assert plan_nauki.zaliczone(historia, LEKCJE) == set()
    krok = plan_nauki.plan(historia, LEKCJE, DZIS)[-1]
    assert krok.tytul == "Dokończ: Pierwsza"
    assert "tylko część" in krok.powod


@pytest.mark.parametrize("dodatki", [{"znaki": 8}, {}, {"znaki": 0}])
def test_cala_lekcja_i_stary_wpis_zaliczaja(dodatki):
    historia = [wpis("Pierwsza", **dodatki)]
    assert plan_nauki.zaliczone(historia, LEKCJE) == {"Pierwsza"}


def test_opis_postepu_z_wlasnym_celem_i_zla_wartoscia():
    assert "Cel: 30 minut." in plan_nauki.opis_postepu(
        [], LEKCJE, DZIS, cel_minut=30)
    for zla in ("30", None, 0, -5, True):
        assert "Cel: 15 minut." in plan_nauki.opis_postepu(
            [], LEKCJE, DZIS, cel_minut=zla)


TRZY = [wpis("Pierwsza", dzien=2), wpis("Druga", dzien=10)]


def rozgrzewka(historia):
    krok = plan_nauki.plan(historia, LEKCJE, DZIS)[0]
    assert krok.tytul.startswith("Rozgrzewka: ")
    return krok


def test_rozgrzewka_to_lekcja_najdluzej_nieruszana():
    krok = rozgrzewka(TRZY)
    assert krok.lekcja == "Pierwsza"
    assert krok.powod == "Ostatnio 20 dni temu. Krótka powtórka."


def test_powtorzona_lekcja_przestaje_byc_najstarsza():
    # Słabsza próba też jest ćwiczeniem, więc odświeża lekcję.
    krok = rozgrzewka(TRZY + [wpis("Pierwsza", celnosc=70, dzien=21),
                              wpis("Druga", dzien=21)])
    assert krok.powod == "Dobrze znana lekcja na początek dnia."


def test_przed_uplywem_tygodnia_zostaje_ostatnio_zaliczona():
    krok = rozgrzewka([wpis("Pierwsza", dzien=16), wpis("Druga", dzien=20)])
    assert krok.lekcja == "Druga"
    assert krok.powod == "Dobrze znana lekcja na początek dnia."


def test_rowno_tydzien_to_juz_powtorka():
    krok = rozgrzewka([wpis("Pierwsza", dzien=15), wpis("Druga", dzien=20)])
    assert (krok.lekcja, krok.powod) == (
        "Pierwsza", "Ostatnio 7 dni temu. Krótka powtórka.")


@pytest.mark.parametrize("data", [None, "", "wczoraj", "2027-01-05T10:00:00"])
def test_wpis_bez_daty_albo_z_przyszlosci_nie_psuje_planu(data):
    zly = dict(wpis("Pierwsza"), data=data)
    krok = rozgrzewka([zly, wpis("Druga", dzien=21)])
    assert krok.powod == "Dobrze znana lekcja na początek dnia."
    assert "-" not in " ".join(k.powod for k in plan_nauki.plan(
        [zly], LEKCJE, DZIS))


def test_rozgrzewka_nie_powtarza_lekcji_glownej():
    kroki = plan_nauki.plan(
        TRZY + [wpis("Pierwsza", celnosc=100, dzien=21)], LEKCJE, DZIS)
    nazwy = [k.lekcja for k in kroki if k.lekcja]
    assert len(nazwy) == len(set(nazwy)) and len(kroki) <= 3
