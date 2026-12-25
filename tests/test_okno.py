"""Testy okna głównego (okno.py): menu, komunikaty błędów, katalog danych.

Uruchom: python -m pytest
"""

import pytest
import wx

import dzwieki
import logika
import okno as okno_mod
from lekcje import LEKCJE


@pytest.fixture(scope="module")
def app():
    """Jedna aplikacja wx na cały moduł testów."""
    aplikacja = wx.App(False)
    yield aplikacja


@pytest.fixture
def okno(app, tmp_path, monkeypatch):
    """Okno z wygaszonym mówieniem i danymi w katalogu tymczasowym."""
    monkeypatch.setattr(okno_mod, "MOWIE", False)
    monkeypatch.setattr(dzwieki, "WYCISZ", True)
    logika.ustaw_katalog_danych(tmp_path)
    frame = okno_mod.GlowneOkno()
    yield frame
    frame.Destroy()
    logika.ustaw_katalog_danych(None)


def wyslij_menu(okno, ident):
    """Wysyła do okna zdarzenie menu jak naciśnięcie pozycji menu."""
    zdarzenie = wx.CommandEvent(wx.EVT_MENU.evtType[0], ident)
    okno.GetEventHandler().ProcessEvent(zdarzenie)


def test_menu_nastepna_lekcja_zmienia_wybor(okno):
    przed = okno.wybor.GetSelection()
    wyslij_menu(okno, okno_mod.ID_NASTEPNA)
    assert okno.wybor.GetSelection() == (przed + 1) % len(LEKCJE)


def test_menu_powtorz_zachowuje_wybor(okno):
    okno.wejscie.SetValue("abc")
    przed = okno.wybor.GetSelection()
    wyslij_menu(okno, okno_mod.ID_POWTORZ)
    assert okno.wybor.GetSelection() == przed
    assert okno.wejscie.GetValue() == ""


def test_menu_podsumowanie_okno_nie_zamyka_sie(okno):
    wyslij_menu(okno, okno_mod.ID_PODSUMOWANIE)
    assert "Zapisane postępy" in okno.komunikat_pole.GetValue()
    assert okno.IsShown() or not okno.IsBeingDeleted()


def test_menu_zakoncz_zamyka_okno(okno):
    wyslij_menu(okno, wx.ID_EXIT)
    assert not okno.IsShown()


def test_sprawdz_blad_pierwszego_znaku(okno):
    wzorzec = okno.aktualny_wzor
    zly = next(c for c in "qwertyuiop" if c != wzorzec[0])
    okno.wejscie.SetValue(zly)
    komunikat = okno.komunikat_pole.GetValue()
    assert "Błąd na pozycji 1" in komunikat


def test_sprawdz_blad_srodkowy_z_postepem(okno):
    wzorzec = okno.aktualny_wzor
    srodek = len(wzorzec) // 2
    zly = "z" if wzorzec[srodek] != "z" else "x"
    okno.wejscie.SetValue(wzorzec[:srodek] + zly + wzorzec[srodek + 1:])
    komunikat = okno.komunikat_pole.GetValue()
    assert "Błąd na pozycji {}".format(srodek + 1) in komunikat
    assert "Postęp:" in komunikat


def test_sprawdz_za_duzo_znakow(okno):
    okno.wejscie.SetValue(okno.aktualny_wzor + "x")
    assert "Za dużo znaków" in okno.komunikat_pole.GetValue()


def test_sprawdz_poprawnie_trwaj(okno):
    wzorzec = okno.aktualny_wzor
    okno.wejscie.SetValue(wzorzec[: len(wzorzec) // 2])
    komunikat = okno.komunikat_pole.GetValue()
    assert "Poprawnie, wpisano" in komunikat


def test_sprawdz_ukonczenie_zapisuje_postepy(okno, tmp_path):
    okno.wejscie.SetValue(okno.aktualny_wzor)
    assert okno.cwiczenie.ukonczone
    assert (tmp_path / "postepy.jsonl").exists()
    assert len(logika.wczytaj_postepy()) == 1


def test_sprawdz_wklejony_caly_tekst_bez_rekordu(okno, tmp_path):
    """Wklejenie całego tekstu kończy lekcję i nie psuje danych projektu.

    Celność i prędkość zależą od zegara; przy bardzo szybkim wklejeniu
    (zegar time.monotonic przeskakuje) może powstać rekord 100% / 180000
    znak/min, więc test nie twierdzi, że rekordu nigdy nie ma. Pilnuje za to,
    żeby dane nie wyciekały do katalogu projektu: fixture ustawia katalog
    na tmp_path i po teście przywraca None, więc sprawdzamy pliki w tmp_path.
    """
    okno.wejscie.SetValue(okno.aktualny_wzor)
    assert okno.cwiczenie.ukonczone
    assert (tmp_path / "postepy.jsonl").exists()
    assert len(logika.wczytaj_historie()) == 1
    assert logika.sciezka_wynikow().parent == tmp_path


def test_dane_leca_do_katalogu_tymczasowego(okno, tmp_path):
    """Zapisy okna trafiają do katalogu tymczasowego, nie do projektu."""
    okno.wejscie.SetValue(okno.aktualny_wzor)
    assert (tmp_path / "postepy.jsonl").exists()
    assert (tmp_path / "ustawienia.json").exists()


def test_poprawiony_blad_znika(okno):
    """Miejsce błędu jest liczone od nowa po każdej zmianie."""
    wzorzec = okno.aktualny_wzor
    zly = next(c for c in "qwertyuiop" if c != wzorzec[0])
    okno.wejscie.SetValue(zly + wzorzec[1:])
    assert okno.cwiczenie.blad == 0
    okno.wejscie.SetValue(wzorzec[: len(wzorzec) // 2])
    assert okno.cwiczenie.blad == -1
    assert "Poprawnie, wpisano" in okno.komunikat_pole.GetValue()


def test_wypowiedz_mowi_bledy_i_ukonczenie(okno):
    """Komunikaty z mow=True trafiają do wypowiedzi (błąd i ukończenie)."""
    mowiane = []
    okno.wypowiedz = mowiane.append
    wzorzec = okno.aktualny_wzor
    zly = next(c for c in "qwertyuiop" if c != wzorzec[0])
    okno.wejscie.SetValue(zly)
    assert any("Ma być" in m for m in mowiane)
    okno.wejscie.SetValue(wzorzec)
    assert any("Lekcja ukończona" in m for m in mowiane)


def test_wypowiedz_mowi_otwarcie_lekcji_i_podsumowanie(okno):
    """Otwarcie lekcji i podsumowanie są mówione (mow=True)."""
    mowiane = []
    okno.wypowiedz = mowiane.append
    okno.wczytaj_lekcje(0)
    assert any(m.startswith("Lekcja:") for m in mowiane)
    wyslij_menu(okno, okno_mod.ID_PODSUMOWANIE)
    assert any("Zapisane postępy" in m for m in mowiane)


def test_wlasny_tekst_pusty_anuluje(okno):
    """Pusty tekst (anulowanie dialogu) nie zmienia trybu ani wzoru."""
    wzorzec_przed = okno.aktualny_wzor
    okno.wlasny_tekst(tekst="")
    assert okno.tryb_wlasny is False
    assert okno.aktualny_wzor == wzorzec_przed
    assert "anulowany" in okno.komunikat_pole.GetValue()


def test_wlasny_tekst_ustawia_wzor(okno):
    """Własny tekst staje się wzorcem do ćwiczenia."""
    okno.wlasny_tekst(tekst="kot ma na imięę")
    assert okno.tryb_wlasny is True
    assert okno.aktualny_wzor == "kot ma na imięę"
    assert okno.wzor.GetValue() == "kot ma na imięę"
    assert okno.wejscie.GetValue() == ""
    assert "Tryb własnego tekstu" in okno.komunikat_pole.GetValue()


def test_wlasny_tekst_ukonczenie_nie_zapisuje_postepu(okno):
    """Ukończenie własnego tekstu nie zapisuje postępu ani rekordu."""
    okno.wlasny_tekst(tekst="ala ma kota")
    okno.wejscie.SetValue("ala ma kota")
    assert okno.cwiczenie.ukonczone is True
    assert "Postęp nie zapisany" in okno.komunikat_pole.GetValue()
    assert logika.wczytaj_postepy() == []
    assert logika.wczytaj_wyniki() == {}


def test_wlasny_tekst_powrot_do_lekcji_resetuje(okno):
    """Wybór lekcji z listy wychodzi z trybu własnego tekstu."""
    okno.wlasny_tekst(tekst="kot ma na imięę")
    assert okno.tryb_wlasny is True
    okno.wczytaj_lekcje(0)
    assert okno.tryb_wlasny is False
    assert okno.aktualny_wzor == LEKCJE[0][1]


def test_trudne_znaki_raportuje_bledy(okno):
    """Ctrl+D podaje najtrudniejsze znaki bieżącego wpisu."""
    wzorzec = okno.aktualny_wzor
    zly = next(c for c in "q w e r t y u i o p".split() if c != wzorzec[0])
    okno.wejscie.SetValue(zly * len(wzorzec))
    wyslij_menu(okno, okno_mod.ID_TRAUDNE)
    assert "Najtrudniejsze znaki" in okno.komunikat_pole.GetValue()


def test_trudne_znaki_bez_danych(okno):
    """Ctrl+D przy pustym wpisu mówi, że brak danych."""
    okno.wejscie.SetValue("")
    wyslij_menu(okno, okno_mod.ID_TRAUDNE)
    assert "Brak danych" in okno.komunikat_pole.GetValue()


def test_tryb_czasowy_60_start(okno):
    """Ctrl+T ustawia limit 60 s i mówi o starcie."""
    wyslij_menu(okno, okno_mod.ID_CAS_60)
    assert okno.cwiczenie.odliczanie == 60
    assert "Tryb na czas: 60 sekund" in okno.komunikat_pole.GetValue()


def test_tryb_czasowy_120_start(okno):
    """Ctrl+Shift+T ustawia limit 120 s."""
    wyslij_menu(okno, okno_mod.ID_CAS_120)
    assert okno.cwiczenie.odliczanie == 120
    assert "Tryb na czas: 120 sekund" in okno.komunikat_pole.GetValue()


def test_tryb_czasowy_koniec_czasu_zapisuje_postep(okno, tmp_path):
    """Po upływie czasu program ogłasza koniec i zapisuje postęp."""
    import time
    wyslij_menu(okno, okno_mod.ID_CAS_60)
    okno.wejscie.SetValue(okno.aktualny_wzor[:3])  # poprawny początek
    okno.cwiczenie.start = time.monotonic() - 61  # czas już minął
    okno._on_timer(None)
    assert okno.cwiczenie.odliczanie == 0
    assert okno.cwiczenie.ukonczone
    komunikat = okno.komunikat_pole.GetValue()
    assert "Czas minął!" in komunikat
    assert "Celność" in komunikat
    assert len(logika.wczytaj_postepy()) == 1


def test_tryb_czasowy_koniec_czasu_puste_pole_bez_zapisu(okno, tmp_path):
    """Koniec czasu przy pustym polu nie zapisuje postępu (niezmiennik
    malpa2: wpisy historii muszą mieć znaki > 0)."""
    import time
    wyslij_menu(okno, okno_mod.ID_CAS_60)
    okno.cwiczenie.start = time.monotonic() - 61  # czas już minął, pole puste
    okno._on_timer(None)
    assert okno.cwiczenie.odliczanie == 0
    assert okno.cwiczenie.ukonczone
    komunikat = okno.komunikat_pole.GetValue()
    assert "Czas minął!" in komunikat
    assert "Postęp nie zapisany" in komunikat
    assert len(logika.wczytaj_postepy()) == 0
    assert len(logika.wczytaj_historie()) == 0


def test_tryb_czasowy_koniec_czasu_pierwszy_znak_bledny_bez_zapisu(okno, tmp_path):
    """Koniec czasu, gdy jedynym wpisem jest błędny pierwszy znak:
    zgodne znaki = 0, więc postęp nie jest zapisywany (druga ścieżka
    zera znaleziona przez malpa2)."""
    import time
    wyslij_menu(okno, okno_mod.ID_CAS_60)
    okno.wejscie.SetValue("¿")  # pierwszy znak błędny względem wzorca
    okno.cwiczenie.start = time.monotonic() - 61
    okno._on_timer(None)
    assert okno.cwiczenie.odliczanie == 0
    assert okno.cwiczenie.ukonczone
    komunikat = okno.komunikat_pole.GetValue()
    assert "Czas minął!" in komunikat
    assert "Postęp nie zapisany" in komunikat
    assert len(logika.wczytaj_postepy()) == 0
    assert len(logika.wczytaj_historie()) == 0


def test_tryb_czasowy_ukończona_lekcja_gasí_timer(okno):
    """Ukończenie lekcji w trybie na czas zatrzymuje timer."""
    wyslij_menu(okno, okno_mod.ID_CAS_60)
    okno.wejscie.SetValue(okno.aktualny_wzor)
    assert okno.cwiczenie.ukonczone
    assert okno.cwiczenie.odliczanie == 0


def test_statyki_pokazuje_pozostaly_czas(okno):
    """W trybie na czas etykieta statyków pokazuje pozostały czas."""
    import time
    wyslij_menu(okno, okno_mod.ID_CAS_60)
    okno.cwiczenie.start = time.monotonic() - 10
    okno.wejscie.SetValue(okno.aktualny_wzor[:3])
    assert "Tryb na czas: pozostało" in okno.statyki_etykieta.GetLabel()


def test_wlasny_tekst_wyłącza_tryb_czasowy(okno):
    """Wejście w własny tekst zeruje limit timera."""
    wyslij_menu(okno, okno_mod.ID_CAS_60)
    okno.wlasny_tekst(tekst="kot ma na imię")
    assert okno.cwiczenie.odliczanie == 0


def test_statystyki_pusta_historia_mowi_brak(okno):
    """Ctrl+B bez historii mówi, że brak zapisanych wyników."""
    wyslij_menu(okno, okno_mod.ID_STATYSTYKI)
    assert "Brak zapisanych wyników" in okno.komunikat_pole.GetValue()


def test_statystyki_z_historia_czyta_pole(okno, tmp_path):
    """Ctrl+B po sesjach pokazuje liczbę sesji i średnie."""
    logika.zapisz_wynik_sesji({"lekcja": "A", "celnosc": 100.0,
                               "znaki_na_minute": 60.0})
    logika.zapisz_wynik_sesji({"lekcja": "B", "celnosc": 90.0,
                                "znaki_na_minute": 50.0})
    wyslij_menu(okno, okno_mod.ID_STATYSTYKI)
    komunikat = okno.komunikat_pole.GetValue()
    assert "Liczba sesji: 2" in komunikat
    assert "Średnia celność" in komunikat


def test_ukonczenie_lekcji_dopisuje_wyniki_jsonl(okno, tmp_path):
    """Ukończenie lekcji zapisuje postęp także do historii (wyniki.jsonl)."""
    okno.wejscie.SetValue(okno.aktualny_wzor)
    assert okno.cwiczenie.ukonczone
    assert len(logika.wczytaj_postepy()) == 1
    assert len(logika.wczytaj_historie()) == 1


def test_dyktando_ukrywa_wzorzec(okno):
    """Ctrl+Y: pole wzorca jest puste, tryb dyktanda aktywny."""
    wyslij_menu(okno, okno_mod.ID_DYKTANDO)
    assert okno.cwiczenie.ze_sluchu
    assert okno.wzor.GetValue() == ""
    assert "Dyktando" in okno.komunikat_pole.GetValue()


def test_dyktando_ukończenie_przywraca_wzorzec(okno):
    """Po wpisaniu całego tekstu ze słuchu wzorzec wraca do pola."""
    wzorzec = okno.aktualny_wzor
    wyslij_menu(okno, okno_mod.ID_DYKTANDO)
    okno.wejscie.SetValue(wzorzec)
    assert okno.cwiczenie.ukonczone
    assert not okno.cwiczenie.ze_sluchu
    assert okno.wzor.GetValue() == wzorzec
    assert len(logika.wczytaj_postepy()) == 1


def test_dyktando_powtórzenie_wychodzi_z_trybu(okno):
    """Ctrl+R w trakcie dyktanda przywraca zwykłą lekcję z widocznym wzorcem."""
    wyslij_menu(okno, okno_mod.ID_DYKTANDO)
    wyslij_menu(okno, okno_mod.ID_POWTORZ)
    assert not okno.cwiczenie.ze_sluchu
    assert okno.wzor.GetValue() == okno.aktualny_wzor


def test_dyktando_na_zywo_porownuje(okno):
    """W dyktandzie widać tylko liczbę znaków, bez podpowiedzi."""
    wyslij_menu(okno, okno_mod.ID_DYKTANDO)
    okno.wejscie.SetValue("x")
    komunikat = okno.komunikat_pole.GetValue()
    assert komunikat.startswith("Dyktando: wpisano 1")


def test_p14_pominiety_znak_daje_jeden_sygnal(okno, monkeypatch):
    sygnaly = []
    monkeypatch.setattr(dzwieki, "bledny_znak", lambda: sygnaly.append(1))
    wz = okno.aktualny_wzor
    for koniec in range(2, 12):
        okno.wejscie.SetValue(wz[1:koniec])
    assert sygnaly == [1]


def test_p14_melodia_nie_wchodzi_do_czasu(okno, monkeypatch):
    import time
    monkeypatch.setattr(dzwieki, "ukonczenie", lambda: time.sleep(0.5))
    okno.cwiczenie.start = time.monotonic() - 1
    okno.wejscie.SetValue(okno.aktualny_wzor)
    assert logika.wczytaj_historie()[-1]["czas_s"] < 1.4


def test_p32_menu_bierze_pozycje_z_menu_py(okno):
    import menu
    pasek = okno.GetMenuBar()
    for _, pozycje in menu.MENU:
        for pozycja in filter(None, pozycje):
            jest = pasek.FindItemById(pozycja[0]) is not None
            assert jest == hasattr(okno, pozycja[2]), pozycja[2]
    assert pasek.GetMenuLabel(0) == "&Lekcje"


def test_p32_stare_pozycje_dzialaja(okno):
    indeks = okno.wybor.GetSelection()
    wyslij_menu(okno, okno_mod.ID_NASTEPNA)
    assert okno.wybor.GetSelection() == indeks + 1
    for numer in range(9001, 9010):
        assert okno.GetMenuBar().FindItemById(numer) is not None
    zamkniete = []
    okno.Bind(wx.EVT_CLOSE, lambda event: zamkniete.append(1))
    wyslij_menu(okno, wx.ID_EXIT)
    assert zamkniete == [1]


def test_p1_pola_maja_etykiete_tuz_przed_soba(okno):
    oczekiwane = ((okno.wybor, "Lekcja:"), (okno.wzor, "Tekst do wpisania:"),
                  (okno.wejscie, "Twój tekst:"),
                  (okno.komunikat_pole, "Komunikat:"))
    for pole, etykieta in oczekiwane:
        poprzednik = pole.GetPrevSibling()
        assert isinstance(poprzednik, wx.StaticText), etykieta
        assert poprzednik.GetLabel() == etykieta


def test_p1_wybor_z_listy_nie_zabiera_fokusu(okno):
    przeniesienia, mowiane = [], []
    okno.wejscie.SetFocus = lambda: przeniesienia.append(1)
    okno.wypowiedz = mowiane.append
    okno.wybor.SetSelection(3)
    zdarzenie = wx.CommandEvent(wx.EVT_CHOICE.evtType[0], okno.wybor.GetId())
    okno.wybor.GetEventHandler().ProcessEvent(zdarzenie)
    assert okno.wybor.GetSelection() == 3
    assert okno.aktualny_wzor == LEKCJE[3][1]
    assert przeniesienia == []
    assert mowiane == []


def test_z3_zapis_ustawien_tylko_przy_zmianie_wartosci(okno, monkeypatch):
    """Z3/R1.3: przeglądanie listy nie pisze na dysk, dopóki wartość
    się nie zmieni; przy zmianie zapisuje dokładnie raz."""
    indeks = okno.wybor.GetSelection()
    logika.zapisz_ustawienia({"ostatnia_lekcja": indeks,
                              "ostatnia_lekcja_nazwa": LEKCJE[indeks][0]})
    zapisy = []
    realny = logika.zapisz_ustawienia

    def liczone(u, sciezka=None):
        zapisy.append(dict(u))
        return realny(u, sciezka)

    monkeypatch.setattr(logika, "zapisz_ustawienia", liczone)
    okno.wczytaj_lekcje(indeks)  # ten sam wybór — brak zapisu
    assert zapisy == []
    inny = (indeks + 1) % len(LEKCJE)
    okno.wczytaj_lekcje(inny)  # wartość się zmieniła — dokładnie jeden zapis
    assert len(zapisy) == 1
    assert zapisy[0]["ostatnia_lekcja"] == inny
    assert zapisy[0]["ostatnia_lekcja_nazwa"] == LEKCJE[inny][0]
    okno.wczytaj_lekcje(inny)  # znowu ta sama wartość — brak zapisu
    assert len(zapisy) == 1
    okno.wczytaj_lekcje(indeks)  # powrót — kolejny zapis (wartość się zmienia)
    assert len(zapisy) == 2
    assert logika.wczytaj_ustawienia()["ostatnia_lekcja"] == indeks


def test_p1_nastepna_lekcja_przenosi_fokus(okno):
    przeniesienia = []
    okno.wejscie.SetFocus = lambda: przeniesienia.append(1)
    wyslij_menu(okno, okno_mod.ID_NASTEPNA)
    assert przeniesienia == [1]


def test_p6_poprawiony_blad_zostaje_w_historii(okno):
    wz = okno.aktualny_wzor
    okno.wejscie.SetValue("#")
    okno.wejscie.SetValue("")
    for koniec in range(1, len(wz) + 1):
        okno.wejscie.SetValue(wz[:koniec])
    wpis = logika.wczytaj_historie()[-1]
    assert wpis["bledy"] == 1
    assert wpis["bledy_znaki"] == {wz[0]: 1}
    wyslij_menu(okno, okno_mod.ID_STATYSTYKI)
    assert "Najtrudniejsze znaki" in okno.komunikat_pole.GetValue()


def test_p6_nowa_lekcja_zeruje_bledy(okno):
    okno.wejscie.SetValue("#")
    wyslij_menu(okno, okno_mod.ID_POWTORZ)
    assert okno.cwiczenie.bledy == {}


def test_p7_wklejenie_nigdy_nie_daje_rekordu(okno):
    import time
    okno.cwiczenie.start = time.monotonic() - 1
    okno.wejscie.SetValue(okno.aktualny_wzor)
    assert okno.cwiczenie.ukonczone
    assert logika.wczytaj_wyniki() == {}
    assert logika.wczytaj_historie()[-1]["wklejony"] is True
    assert "wklejony" in okno.komunikat_pole.GetValue()


def test_i1_raport_i_zapis_w_menu(okno, monkeypatch):
    import raport_okno
    otwarte = []
    monkeypatch.setattr(raport_okno.OknoRaportu, "ShowModal",
                        lambda self: otwarte.append(self.GetTitle()))
    monkeypatch.setattr(raport_okno, "eksportuj",
                        lambda rodzic, historia: "Zapisano 0 wyników.")
    wyslij_menu(okno, okno_mod.ID_RAPORT)
    assert otwarte == ["Raport postępów"]
    wyslij_menu(okno, okno_mod.ID_EKSPORT)
    assert okno.komunikat_pole.GetValue() == "Zapisano 0 wyników."


def test_i1_rezygnacja_z_zapisu_nic_nie_mowi(okno, monkeypatch):
    import raport_okno
    monkeypatch.setattr(raport_okno, "eksportuj", lambda rodzic, historia: "")
    przed = okno.komunikat_pole.GetValue()
    wyslij_menu(okno, okno_mod.ID_EKSPORT)
    assert okno.komunikat_pole.GetValue() == przed


def test_i8_poznaj_klawiature(okno, monkeypatch):
    import klawiatura_okno
    otwarte = []
    monkeypatch.setattr(klawiatura_okno.OknoKlawiatury, "ShowModal",
                        lambda self: otwarte.append(self.GetTitle()))
    poczatek = okno.aktualny_wzor[:3]
    okno.wejscie.SetValue(poczatek)
    wyslij_menu(okno, okno_mod.ID_KLAWIATURA)
    assert otwarte == ["Poznaj klawiaturę"]
    assert okno.wejscie.GetValue() == poczatek


def test_i4_dyktando_z_poziomami(okno, monkeypatch):
    import dyktando_okno
    otwarte = []
    monkeypatch.setattr(dyktando_okno.OknoDyktanda, "ShowModal",
                        lambda self: otwarte.append(1))
    wzorzec = okno.aktualny_wzor
    wyslij_menu(okno, okno_mod.ID_DYKTANDO_POZIOMY)
    assert otwarte == [1]
    assert okno.aktualny_wzor == wzorzec
    assert okno.cwiczenie.ze_sluchu is False


def test_p2_klawisze_odsluchu(okno):
    okno.wczytaj_lekcje([n for n, _ in LEKCJE].index("Krótkie słowa"))
    mowiane = []
    okno.wypowiedz = mowiane.append
    wyslij_menu(okno, okno_mod.ID_CZYTAJ_WZORZEC)
    assert mowiane[-1] == okno.aktualny_wzor
    komunikat = okno.komunikat_pole.GetValue()
    wyslij_menu(okno, okno_mod.ID_CZYTAJ_DALEJ)
    assert mowiane[-1] == logika.nastepne_slowo("", okno.aktualny_wzor)
    wyslij_menu(okno, okno_mod.ID_STAN)
    assert "0 z {}".format(len(okno.aktualny_wzor)) in mowiane[-1]
    assert okno.komunikat_pole.GetValue() == komunikat


def test_p2_stan_podaje_pozostaly_czas(okno):
    import time
    wyslij_menu(okno, okno_mod.ID_CAS_60)
    okno.cwiczenie.start = time.monotonic() - 10
    mowiane = []
    okno.wypowiedz = mowiane.append
    wyslij_menu(okno, okno_mod.ID_STAN)
    assert "pozostało" in mowiane[-1]


def test_p2_f5_powtarza_ostatni_komunikat(okno):
    okno.komunikat("Próba komunikatu.")
    mowiane = []
    okno.wypowiedz = mowiane.append
    wyslij_menu(okno, okno_mod.ID_POWTORZ_KOMUNIKAT)
    assert mowiane == ["Próba komunikatu."]


def wcisnij_enter(okno):
    zdarzenie = wx.CommandEvent(wx.EVT_TEXT_ENTER.evtType[0], okno.wejscie.GetId())
    okno.wejscie.GetEventHandler().ProcessEvent(zdarzenie)


def test_p3_dyktando_nie_zdradza_i_mowi_raz(okno):
    okno.wczytaj_lekcje([n for n, _ in LEKCJE].index("Krótkie słowa"))
    mowiane = []
    okno.wypowiedz = mowiane.append
    wyslij_menu(okno, okno_mod.ID_DYKTANDO)
    assert okno.wzor.GetValue() == ""
    assert mowiane.count(okno.aktualny_wzor) == 1
    ile = len(mowiane)
    okno.wejscie.SetValue("#")
    assert len(mowiane) == ile
    assert "ma być" not in okno.komunikat_pole.GetValue()


def test_p3_enter_konczy_dyktando_z_bledami(okno):
    wyslij_menu(okno, okno_mod.ID_DYKTANDO)
    okno.wejscie.SetValue("zupełnie inny tekst")
    wcisnij_enter(okno)
    assert okno.cwiczenie.ze_sluchu is False
    assert okno.wzor.GetValue() == okno.aktualny_wzor
    assert logika.wczytaj_historie()[-1]["tryb"] == "dyktando"
    assert logika.wczytaj_wyniki() == {}


def test_p3_enter_przy_pustym_polu_nie_konczy(okno):
    wyslij_menu(okno, okno_mod.ID_DYKTANDO)
    wcisnij_enter(okno)
    assert okno.cwiczenie.ze_sluchu is True
    assert logika.wczytaj_historie() == []


def test_p3_dyktando_bez_dzwieku_bledu(okno, monkeypatch):
    sygnaly = []
    monkeypatch.setattr(dzwieki, "bledny_znak", lambda: sygnaly.append(1))
    wyslij_menu(okno, okno_mod.ID_DYKTANDO)
    etykieta = okno.statyki_etykieta.GetLabel()
    okno.wejscie.SetValue("#")
    assert sygnaly == []
    assert okno.statyki_etykieta.GetLabel() == etykieta


def test_p3_idealne_dyktando_zapisuje_sie_raz_i_bez_rekordu(okno):
    wyslij_menu(okno, okno_mod.ID_DYKTANDO)
    okno.wejscie.SetValue(okno.aktualny_wzor)
    assert okno.cwiczenie.ukonczone is True
    historia = logika.wczytaj_historie()
    assert [w["tryb"] for w in historia] == ["dyktando"]
    assert historia[0]["celnosc"] == 100
    assert logika.wczytaj_wyniki() == {}


def test_p5_brak_zapisu_jest_ogloszony(okno, tmp_path):
    przeszkoda = tmp_path / "plik"
    przeszkoda.write_text("x", encoding="utf-8")
    logika.ustaw_katalog_danych(przeszkoda / "dane")
    okno.wejscie.SetValue(okno.aktualny_wzor)
    assert okno.cwiczenie.ukonczone
    assert "Nie udało się zapisać" in okno.komunikat_pole.GetValue()


def test_p8_blad_mowiony_raz_do_poprawienia(okno):
    mowiane = []
    okno.wypowiedz = mowiane.append
    wz = okno.aktualny_wzor
    for koniec in range(1, 6):
        okno.wejscie.SetValue("#" + wz[1:koniec])
    assert sum("Ma być" in m for m in mowiane) == 1
    okno.wejscie.SetValue(wz[:1])
    okno.wejscie.SetValue("#")
    assert sum("Ma być" in m for m in mowiane) == 2


def test_p8_tekst_dyktanda_nie_ucina_zapowiedzi(okno, monkeypatch):
    mowione = []

    class Udawany:
        def powiedz(self, tekst, przerwij=True):
            mowione.append((tekst, przerwij))
            return True

    monkeypatch.setattr(okno_mod, "MOWIE", True)
    okno.mowa = True
    okno.mowca = Udawany()
    okno.wczytaj_lekcje([n for n, _ in LEKCJE].index("Krótkie słowa"))
    wyslij_menu(okno, okno_mod.ID_DYKTANDO)
    assert mowione[-1] == (okno.aktualny_wzor, False)
    assert mowione[-2][1] is True
    assert okno.przerywaj_mowe is True


def test_p9_start_od_lekcji_po_nazwie(app, tmp_path, monkeypatch):
    monkeypatch.setattr(okno_mod, "MOWIE", False)
    logika.ustaw_katalog_danych(tmp_path)
    try:
        logika.zapisz_ustawienia({"ostatnia_lekcja": 0,
                                  "ostatnia_lekcja_nazwa": LEKCJE[5][0]})
        ramka = okno_mod.GlowneOkno()
        assert ramka.wybor.GetSelection() == 5
        ramka.Destroy()
    finally:
        logika.ustaw_katalog_danych(None)


def test_p10_blad_mowiony_nazwa_znaku(okno):
    mowiane = []
    okno.wypowiedz = mowiane.append
    okno.wejscie.SetValue(",")
    assert "jest przecinek" in mowiane[-1]
    assert mowiane[-1].startswith("Ma być ")
    assert "Postęp: 1 z" in okno.komunikat_pole.GetValue()


def test_p12_enter_po_ukonczeniu_daje_nastepna(okno):
    przed = okno.wybor.GetSelection()
    okno.wejscie.SetValue(okno.aktualny_wzor)
    wcisnij_enter(okno)
    assert okno.wybor.GetSelection() == przed + 1
    assert okno.cwiczenie.ukonczone is False


def test_p12_enter_w_trakcie_nie_zmienia_lekcji(okno):
    przed = okno.wybor.GetSelection()
    okno.wejscie.SetValue(okno.aktualny_wzor[:2])
    wcisnij_enter(okno)
    assert okno.wybor.GetSelection() == przed
    assert okno.wejscie.GetValue() == okno.aktualny_wzor[:2]


def test_p12_powtorz_zachowuje_wlasny_tekst(okno):
    okno.wlasny_tekst(tekst="ala ma kota")
    okno.wejscie.SetValue("ala")
    wyslij_menu(okno, okno_mod.ID_POWTORZ)
    assert okno.tryb_wlasny is True
    assert okno.aktualny_wzor == "ala ma kota"
    assert okno.wejscie.GetValue() == ""


def test_p12_podpowiedz_po_ukonczeniu_tylko_raz(okno):
    wz = okno.aktualny_wzor
    okno.wejscie.SetValue(wz)
    mowiane = []
    okno.wypowiedz = mowiane.append
    okno.wejscie.SetValue(wz[:-1])
    assert mowiane == []
    okno.wejscie.SetValue(wz + "a")
    okno.wejscie.SetValue(wz + "ab")
    assert mowiane == [okno_mod.PODPOWIEDZ]


def test_p12_po_ostatniej_lekcji_od_poczatku(okno):
    okno.wczytaj_lekcje(len(LEKCJE) - 1)
    wyslij_menu(okno, okno_mod.ID_NASTEPNA)
    assert okno.wybor.GetSelection() == 0
    assert "od początku" in okno.komunikat_pole.GetValue()


def test_p22_menu_ma_klawisze_dostepu(okno):
    pasek = okno.GetMenuBar()
    for numer in range(pasek.GetMenuCount()):
        assert "&" in pasek.GetMenuLabel(numer)


def test_p22_podsumowanie_tylko_z_biezaca_lekcja(okno):
    for nazwa, _ in LEKCJE[:10]:
        logika.zapisz_najlepszy_wynik(nazwa, 95.0, 88.0)
    okno.wczytaj_lekcje(2)
    wyslij_menu(okno, okno_mod.ID_PODSUMOWANIE)
    tekst = okno.komunikat_pole.GetValue()
    assert LEKCJE[2][0] in tekst
    assert LEKCJE[7][0] not in tekst
    assert "10" in tekst


def test_p13_tryb_na_czas_ma_dlugi_tekst_i_nie_daje_rekordu(okno):
    import time
    okno.wczytaj_lekcje([n for n, _ in LEKCJE].index("Krótkie słowa"))
    lekcja = okno.aktualny_wzor
    wyslij_menu(okno, okno_mod.ID_CAS_60)
    assert len(okno.aktualny_wzor) >= 600
    assert okno.wzor.GetValue() == okno.aktualny_wzor
    mowiane = []
    okno.wypowiedz = mowiane.append
    wyslij_menu(okno, okno_mod.ID_CZYTAJ_WZORZEC)
    assert mowiane == [lekcja]
    okno.wejscie.SetValue(okno.aktualny_wzor[:15])
    okno.cwiczenie.start = time.monotonic() - 61
    okno._on_timer(None)
    assert logika.wczytaj_historie()[-1]["tryb"] == "na czas 60"
    assert logika.wczytaj_wyniki() == {}
    wyslij_menu(okno, okno_mod.ID_POWTORZ)
    assert okno.cwiczenie.odliczanie == 60


def test_p13_ostrzezenie_o_10_sekundach_raz(okno):
    import time
    wyslij_menu(okno, okno_mod.ID_CAS_60)
    mowiane = []
    okno.wypowiedz = mowiane.append
    okno.cwiczenie.start = time.monotonic() - 30
    okno._on_timer(None)
    assert mowiane == []
    okno.cwiczenie.start = time.monotonic() - 52
    for _ in range(3):
        okno._on_timer(None)
    assert mowiane == ["Zostało 10 sekund."]


def test_p23_f4_w_dyktandzie_nie_klamie(okno):
    mowiane = []
    okno.wypowiedz = mowiane.append
    wyslij_menu(okno, okno_mod.ID_DYKTANDO)
    okno.wejscie.SetValue("##")
    wyslij_menu(okno, okno_mod.ID_STAN)
    assert "Wpisano 2 z" in mowiane[-1]
    assert "łęd" not in mowiane[-1]


def test_p23_f4_w_lekcji_nadal_podaje_bledy(okno):
    okno.wejscie.SetValue("##")
    mowiane = []
    okno.wypowiedz = mowiane.append
    wyslij_menu(okno, okno_mod.ID_STAN)
    assert "Wpisano 2 z" in mowiane[-1]
    assert "Ma być" in mowiane[-1] and "Pozycja 1." in mowiane[-1]


def test_p23_podpowiedz_po_dyktandzie(okno):
    wyslij_menu(okno, okno_mod.ID_DYKTANDO)
    okno.wejscie.SetValue("cokolwiek")
    wcisnij_enter(okno)
    komunikat = okno.komunikat_pole.GetValue()
    assert komunikat.endswith("Enter: dalej, Ctrl+Y: powtórz dyktando.")
    assert "Ctrl+R" not in komunikat


def test_p23_wlasny_tekst_da_sie_wpisac(okno):
    okno.wlasny_tekst(tekst="„Tak”\u00a0– rzekł…")
    assert okno.aktualny_wzor == '"Tak" - rzekł...'
    assert "zamieniłem" in okno.komunikat_pole.GetValue()
    okno.wlasny_tekst(tekst="ala ma kota")
    assert "zamieniłem" not in okno.komunikat_pole.GetValue()


def test_p15_nowe_pola_ustawien(okno):
    import ustawienia_okno
    dialog = ustawienia_okno.UstawieniaOkno(okno, okno.zastosuj_ustawienia)
    try:
        for pole, nazwa in ((dialog.oglaszanie_wybor, "Co mówić podczas pisania:"),
                            (dialog.motyw_wybor, "Kolory:"),
                            (dialog.skala_wybor, "Wielkość czcionki:")):
            etykieta = pole.GetPrevSibling()
            assert isinstance(etykieta, wx.StaticText)
            assert etykieta.GetLabel() == nazwa
        dialog.oglaszanie_wybor.SetSelection(2)
        dialog.motyw_wybor.SetSelection(1)
        dialog.skala_wybor.SetSelection(3)
        dialog.zapisz()
    finally:
        dialog.Destroy()
    u = logika.wczytaj_ustawienia()
    assert (u["oglaszanie"], u["skala"]) == ("nic", 175)
    assert u["motyw"] == okno_mod.motyw.NAZWY[1][0]
    assert okno.oglaszanie == "nic"


def test_p15_co_mowic_podczas_pisania(okno):
    wz = okno.aktualny_wzor
    mowiane = []
    okno.wypowiedz = mowiane.append
    okno.oglaszanie = "nic"
    okno.wejscie.SetValue("#")
    assert mowiane == []
    okno.wejscie.SetValue("")
    okno.oglaszanie = "znaki"
    okno.wejscie.SetValue(wz[:1])
    assert mowiane == [okno_mod.wymowa.nazwa_znaku(wz[1])]


def test_p16_pomoc_zna_wszystkie_skroty(okno, monkeypatch):
    import pomoc_okno
    otwarte = []
    monkeypatch.setattr(pomoc_okno.OknoPomocy, "ShowModal",
                        lambda self: otwarte.append(1))
    wyslij_menu(okno, okno_mod.ID_POMOC)
    assert otwarte == [1]
    tekst = pomoc_okno.tekst_pomocy(okno.GetMenuBar())
    for skrot in ("F1", "F2", "F5", "Ctrl+N", "Ctrl+Y"):
        assert skrot in tekst, skrot


def test_p17_liczby_po_polsku(okno):
    import time
    for celnosc in (95.0, 96.0):
        logika.zapisz_wynik_sesji({"lekcja": "A", "celnosc": celnosc,
                                   "znaki_na_minute": 60.0})
    wyslij_menu(okno, okno_mod.ID_PODSUMOWANIE)
    tekst = okno.komunikat_pole.GetValue()
    assert "2 lekcje" in tekst and "95,5%" in tekst
    okno.cwiczenie.start = time.monotonic() - 10
    okno.wejscie.SetValue(okno.aktualny_wzor)
    assert "Celność 100%" in okno.komunikat_pole.GetValue()


def test_p19_bez_danych_zostaje_lekcja(okno):
    wzorzec = okno.aktualny_wzor
    wyslij_menu(okno, okno_mod.ID_TRENING)
    assert okno.aktualny_wzor == wzorzec
    assert okno.plan == []
    assert "Najpierw ukończ" in okno.komunikat_pole.GetValue()


def test_p19_trening_od_poczatku_do_konca(okno):
    for _ in range(3):
        logika.zapisz_wynik_sesji({
            "lekcja": LEKCJE[0][0], "celnosc": 80.0, "znaki_na_minute": 60.0,
            "znaki": 40, "bledy": 9, "bledy_znaki": {"ż": 9}})
    wyslij_menu(okno, okno_mod.ID_TRENING)
    ile = len(okno.plan)
    assert ile > 0
    assert "ż" in okno.aktualny_wzor
    pierwszy = okno.aktualny_wzor
    okno.wejscie.SetValue(pierwszy)
    wyslij_menu(okno, okno_mod.ID_POWTORZ)
    assert (okno.aktualny_wzor, len(okno.plan)) == (pierwszy, ile)
    for _ in range(ile):
        okno.wejscie.SetValue(okno.aktualny_wzor)
        assert okno.cwiczenie.ukonczone is True
        assert logika.wczytaj_historie()[-1]["tryb"] == "trening"
        wcisnij_enter(okno)
    assert okno.plan == []
    assert okno.komunikat_pole.GetValue().startswith("Trening ukończony.")
    assert okno.aktualny_wzor == LEKCJE[okno.wybor.GetSelection()][1]
    assert logika.wczytaj_wyniki() == {}


def _p24_z_oknem(okno, monkeypatch, zmiana):
    """Ctrl+L, w oknie wykonuje zmiana(dialog) i zamyka je."""
    import moje_lekcje_okno
    monkeypatch.setattr(moje_lekcje_okno.OknoMoichLekcji, "ShowModal",
                        lambda dialog: zmiana(dialog))
    monkeypatch.setattr(moje_lekcje_okno.OknoMoichLekcji, "potwierdz",
                        lambda dialog, pytanie: True)
    wyslij_menu(okno, okno_mod.ID_MOJE_LEKCJE)


def _p24_dodaj(nazwa, tekst):
    def zmiana(dialog):
        dialog.nazwa.SetValue(nazwa)
        dialog.tekst.SetValue(tekst)
        dialog.zapisz()
    return zmiana


def test_p24_dodanie_lekcji_nie_przerywa_cwiczenia(okno, monkeypatch):
    ile, wzorzec = okno.wybor.GetCount(), okno.aktualny_wzor
    okno.wejscie.SetValue(wzorzec[:2])
    _p24_z_oknem(okno, monkeypatch, _p24_dodaj("Moje imiona", "Ala Ola"))
    assert okno.wybor.GetCount() == ile + 1
    assert okno.wybor.GetString(ile) == "Moje imiona"
    assert (okno.aktualny_wzor, okno.wejscie.GetValue()) == (wzorzec, wzorzec[:2])
    assert "odświeżona" in okno.komunikat_pole.GetValue()
    okno.wczytaj_lekcje(ile)
    okno.wejscie.SetValue("Ala Ola")
    assert logika.wczytaj_historie()[-1]["lekcja"] == "Moje imiona"


def test_p24_poprawiona_i_usunieta_biezaca_lekcja(okno, monkeypatch):
    ile = okno.wybor.GetCount()
    _p24_z_oknem(okno, monkeypatch, _p24_dodaj("Moja", "kot"))
    okno.wczytaj_lekcje(ile)

    def popraw(dialog):
        dialog.popraw()
        dialog.tekst.SetValue("pies")
        dialog.zapisz()

    _p24_z_oknem(okno, monkeypatch, popraw)
    assert (okno.wybor.GetSelection(), okno.aktualny_wzor) == (ile, "pies")
    _p24_z_oknem(okno, monkeypatch, lambda dialog: dialog.usun())
    assert okno.wybor.GetCount() == ile
    assert (okno.wybor.GetSelection(), okno.aktualny_wzor) == (0, LEKCJE[0][1])


def test_p24_nazwa_lekcji_programu_jest_zajeta(okno, monkeypatch):
    ile = okno.wybor.GetCount()
    _p24_z_oknem(okno, monkeypatch, _p24_dodaj(LEKCJE[0][0], "kot"))
    assert okno.wybor.GetCount() == ile


def test_p24_wlasna_lekcja_po_ponownym_uruchomieniu(okno, monkeypatch):
    ile = okno.wybor.GetCount()
    _p24_z_oknem(okno, monkeypatch, _p24_dodaj("Moja", "kot"))
    okno.wczytaj_lekcje(ile)
    drugie = okno_mod.GlowneOkno()
    try:
        assert drugie.wybor.GetStringSelection() == "Moja"
        assert drugie.aktualny_wzor == "kot"
    finally:
        drugie.Destroy()


def _p25_wybierz(okno, monkeypatch, wybor):
    """Ctrl+P; wybor(kroki) zwraca krok do wybrania albo None."""
    import plan_okno
    kroki = []

    def pokaz(dialog):
        kroki.extend(dialog.kroki)
        dialog.wybrany = wybor(dialog.kroki)

    monkeypatch.setattr(plan_okno.OknoPlanu, "ShowModal", pokaz)
    wyslij_menu(okno, okno_mod.ID_CO_DALEJ)
    return kroki


def _p25_pisz(okno, tekst):
    """Po kawałku, bo długi tekst naraz program uznaje za wklejony."""
    okno.wejscie.SetValue(tekst[:1])
    okno.cwiczenie.start -= 30  # zegar Windows skacze co 15 ms, a 0 s to 0%
    for i in range(10, len(tekst) + 10, 10):
        okno.wejscie.SetValue(tekst[:i])


def test_p25_wybrana_lekcja_sie_wczytuje(okno, monkeypatch):
    okno.wczytaj_lekcje(1)
    _p25_pisz(okno, okno.aktualny_wzor)
    kroki = _p25_wybierz(okno, monkeypatch, lambda kroki: kroki[-1])
    assert kroki[-1].lekcja == LEKCJE[2][0]
    assert okno.wybor.GetSelection() == 2
    assert (okno.aktualny_wzor, okno.wejscie.GetValue()) == (LEKCJE[2][1], "")


def test_p25_zamkniecie_nie_przerywa_cwiczenia(okno, monkeypatch):
    okno.wejscie.SetValue(okno.aktualny_wzor[:2])
    _p25_wybierz(okno, monkeypatch, lambda kroki: None)
    assert okno.wejscie.GetValue() == okno.aktualny_wzor[:2]


def test_p25_krok_treningu_zaczyna_trening(okno, monkeypatch):
    wz = LEKCJE[0][1]
    okno.wczytaj_lekcje(0)
    okno.wejscie.SetValue("x" + wz[1:3])
    _p25_pisz(okno, wz)
    assert logika.wczytaj_historie()[-1]["bledy_znaki"]
    kroki = _p25_wybierz(
        okno, monkeypatch,
        lambda kroki: next((k for k in kroki if k.rodzaj == "trening"), None))
    assert "trening" in [k.rodzaj for k in kroki]
    assert okno.plan
    assert okno.aktualny_wzor == okno.plan[0].tekst


def _p26_wczytaj(okno, monkeypatch, tmp_path, zgoda):
    """Kopia z innego komputera: duża czcionka, własna lekcja, jeden wynik."""
    import kopia_okienka
    import kopia_postepow
    import ustawienia
    inny = tmp_path / "inny"
    inny.mkdir()
    ustawienia.zmien(inny / "ustawienia.json", skala=200, ignoruj_wielkosc=True)
    (inny / "moje_lekcje.txt").write_text("Z kopii|kot\n", encoding="utf-8")
    (inny / "wyniki.jsonl").write_text('{"lekcja": "Z kopii"}\n', encoding="utf-8")
    plik = tmp_path / "kopia.zip"
    assert kopia_postepow.zapisz(inny, plik)[0]
    monkeypatch.setattr(kopia_okienka, "_wybierz", lambda rodzic, zapis: str(plik))
    monkeypatch.setattr(kopia_okienka, "_potwierdz", lambda rodzic, pytanie: zgoda)
    monkeypatch.setattr(kopia_okienka, "_powiadom", lambda rodzic, tekst: None)
    wyslij_menu(okno, okno_mod.ID_KOPIA_WCZYTAJ)


def test_p26_wczytana_kopia_dziala_od_razu(okno, monkeypatch, tmp_path):
    ile = okno.wybor.GetCount()
    _p26_wczytaj(okno, monkeypatch, tmp_path, zgoda=True)
    assert okno.wyglad()[1] == 200
    assert okno.ignoruj_check.GetValue() is True
    assert okno.wybor.GetString(ile) == "Z kopii"
    assert logika.wczytaj_historie()[-1]["lekcja"] == "Z kopii"
    assert "z kopii" in okno.komunikat_pole.GetValue()


def test_p26_odmowa_niczego_nie_zmienia(okno, monkeypatch, tmp_path):
    ile, komunikat = okno.wybor.GetCount(), okno.komunikat_pole.GetValue()
    _p26_wczytaj(okno, monkeypatch, tmp_path, zgoda=False)
    assert okno.wybor.GetCount() == ile
    assert okno.wyglad()[1] == 100
    assert okno.komunikat_pole.GetValue() == komunikat


def test_p26_zapis_kopii(okno, monkeypatch, tmp_path):
    import kopia_okienka
    import kopia_postepow
    plik = tmp_path / "nowa.zip"
    monkeypatch.setattr(kopia_okienka, "_wybierz", lambda rodzic, zapis: str(plik))
    monkeypatch.setattr(kopia_okienka, "_powiadom", lambda rodzic, tekst: None)
    wyslij_menu(okno, okno_mod.ID_KOPIA_ZAPISZ)
    assert "ustawienia.json" in kopia_postepow.wczytaj(plik)[0]


def test_p27_o_tej_lekcji(okno):
    wpisane = okno.aktualny_wzor[:2]
    okno.wejscie.SetValue(wpisane)
    wyslij_menu(okno, okno_mod.ID_O_LEKCJI)
    tekst = okno.komunikat_pole.GetValue()
    assert tekst.startswith("Lekcja 1 z {}: ".format(len(LEKCJE)))
    assert "Nowe klawisze: " in tekst
    assert tekst.endswith("Poziom 1. Klawisze. Temat: Pierwsze klawisze.")
    assert okno.wejscie.GetValue() == wpisane


def test_p27_opis_dotyczy_wybranej_lekcji(okno):
    okno.wczytaj_lekcje(3)
    wyslij_menu(okno, okno_mod.ID_O_LEKCJI)
    assert okno.komunikat_pole.GetValue().startswith("Lekcja 4 z ")


def test_p27_wlasna_lekcja_nie_ma_poziomu(okno):
    okno.sciezka_moich_lekcji().write_text("Imiona|Ala i Ola\n", encoding="utf-8")
    okno.odswiez_lekcje()
    okno.wczytaj_lekcje(len(LEKCJE) - 1)
    wyslij_menu(okno, okno_mod.ID_O_LEKCJI)
    assert okno.komunikat_pole.GetValue().endswith("\nMoje lekcje.")


def test_poziomy_kursu_w_planie_i_raporcie(okno, monkeypatch):
    logika.dodaj_rekord_historii({
        "data": "2026-12-01T10:00:00", "lekcja": LEKCJE[0][0], "celnosc": 99.0,
        "znaki": len(LEKCJE[0][1]), "czas_s": 30, "znaki_na_minute": 90})
    teksty = []
    monkeypatch.setattr("plan_okno.OknoPlanu.ShowModal",
                        lambda self: teksty.append(self.postep.GetValue()))
    monkeypatch.setattr("raport_okno.OknoRaportu.ShowModal",
                        lambda self: teksty.append(self.pole.GetValue()))
    wyslij_menu(okno, okno_mod.ID_CO_DALEJ)
    wyslij_menu(okno, okno_mod.ID_RAPORT)
    w_planie, w_raporcie = teksty
    assert w_planie.endswith("\n1. Klawisze: zaliczone 1 z 29.")
    assert "Poziomy kursu\n1. Klawisze: zaliczone 1 z 29.\n2. " in w_raporcie


def _p29_otworz(okno, monkeypatch, tmp_path):
    """Plik z dwoma fragmentami, wybrany bez pokazywania okienek."""
    import tekst_z_pliku_okno
    import teksty_z_plikow
    plik = tmp_path / "ala.txt"
    plik.write_text("Ala ma kota i psa, a kot ma Alę i dom.\n"
                    "To jest drugi akapit tego pliku.", encoding="utf-8")
    sesja = teksty_z_plikow.otworz(plik, tmp_path, 40)
    monkeypatch.setattr(tekst_z_pliku_okno, "wybierz_fragment",
                        lambda rodzic, katalog, wyglad=None: sesja)
    wyslij_menu(okno, okno_mod.ID_Z_PLIKU)
    assert okno.aktualny_wzor == sesja.fragmenty[0]
    return sesja


def test_p29_plik_po_kolei(okno, monkeypatch, tmp_path):
    sesja = _p29_otworz(okno, monkeypatch, tmp_path)
    assert okno.komunikat_pole.GetValue().startswith(
        "Fragment 1 z 2, plik ala.txt.")
    okno.wejscie.SetValue(okno.aktualny_wzor)
    wx.GetApp().ProcessPendingEvents()
    assert okno.aktualny_wzor == sesja.fragmenty[1]
    assert okno.wejscie.GetValue() == ""
    komunikat = okno.komunikat_pole.GetValue()
    assert komunikat.startswith("Fragment przepisany")
    assert "Fragment 2 z 2" in komunikat
    okno.wejscie.SetValue(okno.aktualny_wzor)
    wx.GetApp().ProcessPendingEvents()
    assert "ostatni fragment" in okno.komunikat_pole.GetValue()
    assert okno.sesja_pliku is None
    assert sesja.zrobione() == 2
    assert logika.wczytaj_historie() == []


def test_p29_powtorka_nie_gubi_pliku(okno, monkeypatch, tmp_path):
    sesja = _p29_otworz(okno, monkeypatch, tmp_path)
    okno.wejscie.SetValue(okno.aktualny_wzor[:5])
    okno.powtorz_lekcje()
    assert okno.wejscie.GetValue() == ""
    assert okno.sesja_pliku is sesja
    assert okno.aktualny_wzor == sesja.fragmenty[0]


def test_p29_inne_cwiczenie_konczy_plik(okno, monkeypatch, tmp_path):
    sesja = _p29_otworz(okno, monkeypatch, tmp_path)
    okno.wlasny_tekst(tekst="inny tekst")
    assert okno.sesja_pliku is None
    okno.wejscie.SetValue("inny tekst")
    wx.GetApp().ProcessPendingEvents()
    assert okno.aktualny_wzor == "inny tekst"
    assert sesja.zrobione() == 0


def test_p29_rezygnacja_niczego_nie_zmienia(okno, monkeypatch):
    import tekst_z_pliku_okno
    monkeypatch.setattr(tekst_z_pliku_okno, "wybierz_fragment",
                        lambda rodzic, katalog, wyglad=None: None)
    wzor, komunikat = okno.aktualny_wzor, okno.komunikat_pole.GetValue()
    wyslij_menu(okno, okno_mod.ID_Z_PLIKU)
    assert okno.aktualny_wzor == wzor
    assert okno.komunikat_pole.GetValue() == komunikat


def _p31_udawaj_okna(monkeypatch, odpowiedz):
    """Okna modalne nie są pokazywane, tylko liczone."""
    import pierwsze_kroki_okno
    pytania, otwarte = [], []
    monkeypatch.setattr(wx.MessageDialog, "ShowModal",
                        lambda self: pytania.append(1) or odpowiedz)
    monkeypatch.setattr(pierwsze_kroki_okno.OknoPierwszychKrokow, "ShowModal",
                        lambda self: otwarte.append(1))
    return pytania, otwarte


def test_p31_nowa_osoba_dostaje_pytanie_tylko_raz(okno, monkeypatch):
    pytania, otwarte = _p31_udawaj_okna(monkeypatch, wx.ID_YES)
    okno.zaproponuj_pierwsze_kroki()
    assert pytania == [1] and otwarte == [1]
    assert okno.komunikat_pole.GetValue().startswith("Lekcja: ")
    # Zmiana lekcji i drugie okno nie gubią zapamiętanej odpowiedzi.
    okno.nastepna_lekcja()
    okno.zaproponuj_pierwsze_kroki()
    drugie = okno_mod.GlowneOkno()
    try:
        drugie.zaproponuj_pierwsze_kroki()
    finally:
        drugie.Destroy()
    assert pytania == [1] and otwarte == [1]


def test_p31_odmowa_i_menu(okno, monkeypatch):
    pytania, otwarte = _p31_udawaj_okna(monkeypatch, wx.ID_CANCEL)
    okno.zaproponuj_pierwsze_kroki()
    assert pytania == [1] and otwarte == []
    wyslij_menu(okno, okno_mod.ID_PIERWSZE_KROKI)
    assert otwarte == [1]


def test_p31_kto_juz_cwiczyl_nie_jest_pytany(okno, monkeypatch):
    pytania, otwarte = _p31_udawaj_okna(monkeypatch, wx.ID_YES)
    okno.wejscie.SetValue(okno.aktualny_wzor)
    assert len(logika.wczytaj_historie()) == 1
    okno.zaproponuj_pierwsze_kroki()
    assert pytania == [] and otwarte == []


def test_p31_main_otwiera_nawigacje_po_pokazaniu_okna():
    from pathlib import Path
    kod = Path(okno_mod.__file__).with_name("main.py").read_text(encoding="utf-8")
    # Pierwsze kroki są teraz oferowane z ekranu startowego (lub bez niego,
    # jeśli użytkownik wyłączył ekran). Okno główne musi już być pokazane.
    assert kod.index(".Show()") < kod.index("wx.CallAfter(otworz_start, okna[0])")


def test_p33_po_slowie_i_po_znaku(okno, monkeypatch):
    import po_kawalku_okno
    otwarte = []
    monkeypatch.setattr(po_kawalku_okno.OknoPoKawalku, "ShowModal",
                        lambda self: otwarte.append((self.tryb, self.cwiczenie)))
    okno.wejscie.SetValue(okno.aktualny_wzor[:3])
    wyslij_menu(okno, okno_mod.ID_PO_SLOWIE)
    wyslij_menu(okno, okno_mod.ID_PO_ZNAKU)
    assert [tryb for tryb, _ in otwarte] == ["slowo", "znak"]
    assert otwarte[0][1].cel == okno.aktualny_wzor.split()[0]
    assert otwarte[1][1].cel == okno.aktualny_wzor[0]
    # Przerwane ćwiczenie czeka tam, gdzie było.
    assert okno.wejscie.GetValue() == okno.aktualny_wzor[:3]
    assert logika.wczytaj_historie() == []


def test_p33_dziala_z_wlasnym_tekstem(okno, monkeypatch):
    import po_kawalku_okno
    cele = []
    monkeypatch.setattr(po_kawalku_okno.OknoPoKawalku, "ShowModal",
                        lambda self: cele.append(self.cwiczenie.cel))
    okno.wlasny_tekst(tekst="Dom i las")
    wyslij_menu(okno, okno_mod.ID_PO_SLOWIE)
    assert cele == ["Dom"]
    assert okno.tryb_wlasny


def aktywuj_p34(okno, aktywne):
    okno.ProcessEvent(wx.ActivateEvent(wx.wxEVT_ACTIVATE, aktywne, okno.GetId()))


def test_p34_przerwa_nie_liczy_sie_do_czasu(okno):
    okno.wejscie.SetValue(okno.aktualny_wzor[:3])
    okno.cwiczenie.start -= 30
    aktywuj_p34(okno, False)
    okno.cwiczenie.przerwa_od -= 20  # tak, jakby okno było nieaktywne od 20 sekund
    aktywuj_p34(okno, False)
    aktywuj_p34(okno, True)
    import time
    assert 9 < time.monotonic() - okno.cwiczenie.start < 13
    assert okno.cwiczenie.przerwa_od is None


def test_p34_tryb_na_czas_nie_konczy_sie_w_przerwie(okno):
    okno.start_tryb_czasowy(limit=60)
    okno.wejscie.SetValue(okno.aktualny_wzor[:3])
    aktywuj_p34(okno, False)
    okno.cwiczenie.start -= 100
    okno.cwiczenie.przerwa_od -= 90
    okno._on_timer(None)
    assert not okno.cwiczenie.ukonczone
    aktywuj_p34(okno, True)
    okno._on_timer(None)
    assert not okno.cwiczenie.ukonczone and okno.cwiczenie.odliczanie == 60
    okno.cwiczenie.start -= 100
    okno._on_timer(None)
    assert okno.cwiczenie.ukonczone


def test_p34_nowe_cwiczenie_w_przerwie_zaczyna_od_zera(okno):
    okno.wejscie.SetValue(okno.aktualny_wzor[:3])
    aktywuj_p34(okno, False)
    okno.wczytaj_lekcje(1)
    aktywuj_p34(okno, True)
    assert okno.cwiczenie.start is None and okno.cwiczenie.przerwa_od is None


@pytest.fixture
def slychac_p35(okno):
    mowione = []
    okno.wypowiedz = mowione.append
    return mowione


def test_p35_f2_i_f3_literuja_zbitki(okno, slychac_p35):
    okno.wlasny_tekst(tekst="fff jj dom")
    okno.czytaj_wzorzec()
    assert slychac_p35[-1] == "f f f, j j, dom"
    okno.wejscie.SetValue("fff")
    okno.czytaj_dalej()
    assert slychac_p35[-1] == "spacja, j j"


@pytest.mark.parametrize("start", ["start_dyktando", "start_tryb_czasowy"])
def test_p35_start_trybu_bez_ucietej_nazwy_lekcji(okno, slychac_p35, start):
    getattr(okno, start)()
    assert not [m for m in slychac_p35 if m.startswith("Lekcja:")]
    assert "—" not in "".join(slychac_p35)


def test_p35_dyktando_czyta_zbitki_po_literach(okno, slychac_p35):
    import czytanie
    okno.wczytaj_lekcje(0)
    okno.start_dyktando()
    assert slychac_p35[-1] == czytanie.do_sluchania(LEKCJE[0][1])


def test_p35_nowa_lekcja_mowi_o_f2(okno, slychac_p35):
    okno.wczytaj_lekcje(1)
    assert slychac_p35[-1].endswith("Wpisz podany tekst, F2 go czyta.")


def test_p35_predkosc_slowami(okno, slychac_p35):
    for _ in range(2):  # za drugim razem pada też najlepszy wynik
        okno.wczytaj_lekcje(1)
        okno.wejscie.SetValue(okno.aktualny_wzor[:3])
        okno.cwiczenie.start -= 30
        okno.wejscie.SetValue(okno.aktualny_wzor[:-1])
        okno.wejscie.SetValue(okno.aktualny_wzor)
        assert "na minutę" in slychac_p35[-1]
    okno.start_tryb_czasowy(limit=60)
    okno.wejscie.SetValue(okno.aktualny_wzor[:3])
    okno.cwiczenie.start -= 100
    okno._on_timer(None)
    assert "Czas minął" in slychac_p35[-1] and "na minutę" in slychac_p35[-1]
    assert not [m for m in slychac_p35 if "znak/min" in m]


def test_p35_enter_po_wlasnym_tekscie_powtarza_wynik(okno, slychac_p35):
    okno.wlasny_tekst(tekst="Dom i las")
    okno.wejscie.SetValue("Dom")
    okno.enter_w_polu()
    assert "3 z 9" in slychac_p35[-1]
    okno.wejscie.SetValue("Dom i las")
    wynik = slychac_p35[-1]
    assert "ukończone" in wynik and "znak/min" not in wynik
    okno.enter_w_polu()
    assert slychac_p35[-1] == wynik


def test_p36_trening_skrotow_z_menu(okno, monkeypatch):
    import skroty_trening_okno
    otwarte = []
    monkeypatch.setattr(skroty_trening_okno.OknoTreninguSkrotow, "ShowModal",
                        lambda self: otwarte.append(self.GetTitle()))
    okno.wejscie.SetValue(okno.aktualny_wzor[:3])
    wyslij_menu(okno, okno_mod.ID_TRENING_SKROTOW)
    assert otwarte == ["Trening skrótów"]
    # Przerwane ćwiczenie czeka tam, gdzie było.
    assert okno.wejscie.GetValue() == okno.aktualny_wzor[:3]
    assert logika.wczytaj_historie() == []


def test_p37_co_dalej_podaje_wlasny_cel(okno, monkeypatch):
    import plan_nauki
    cele = []
    prawdziwy = plan_nauki.opis_postepu

    def podsluch(*args, **kw):
        cele.append(prawdziwy(*args, **kw))
        return cele[-1]

    monkeypatch.setattr(plan_nauki, "opis_postepu", podsluch)
    monkeypatch.setattr("plan_okno.OknoPlanu.ShowModal", lambda self: None)
    dane = logika.wczytaj_ustawienia()
    dane["cel_minut"] = 45
    logika.zapisz_ustawienia(dane)
    wyslij_menu(okno, okno_mod.ID_CO_DALEJ)
    assert "Cel: 45 minut." in cele[0]


def test_p40_klawiatura_numeryczna_z_menu(okno, monkeypatch):
    import numeryczna_okno
    otwarte = []
    monkeypatch.setattr(numeryczna_okno.OknoKlawiaturyNumerycznej, "ShowModal",
                        lambda self: otwarte.append(self.GetTitle()))
    okno.wejscie.SetValue(okno.aktualny_wzor[:3])
    wyslij_menu(okno, okno_mod.ID_KLAWIATURA_NUMERYCZNA)
    assert otwarte == ["Klawiatura numeryczna"]
    assert okno.wejscie.GetValue() == okno.aktualny_wzor[:3]
    assert logika.wczytaj_historie() == []


def test_p41_zlap_klawisz_z_menu(okno, monkeypatch):
    import gra_klawisze_okno
    otwarte = []
    monkeypatch.setattr(gra_klawisze_okno.OknoGry, "ShowModal",
                        lambda self: otwarte.append(self.GetTitle()))
    okno.wejscie.SetValue(okno.aktualny_wzor[:3])
    wyslij_menu(okno, okno_mod.ID_ZLAP_KLAWISZ)
    assert otwarte == ["Złap klawisz"]
    assert okno.wejscie.GetValue() == okno.aktualny_wzor[:3]
    assert logika.wczytaj_historie() == []


def test_p42_start_na_zaliczonej_lekcji_podpowiada(okno):
    assert "zaliczona" not in okno.komunikat_pole.GetValue()
    nazwa, tekst = LEKCJE[okno.wybor.GetSelection()]
    logika.dodaj_rekord_historii({
        "data": "2026-12-22T10:00:00", "lekcja": nazwa, "czas_s": 30,
        "znaki": len(tekst), "bledy": 0, "celnosc": 100.0,
        "znaki_na_minute": 90.0})
    drugie = okno_mod.GlowneOkno()
    try:
        komunikat = drugie.komunikat_pole.GetValue()
        assert komunikat.startswith("Lekcja: " + nazwa)
        assert komunikat.count("Ctrl+N: następna lekcja") == 1
    finally:
        drugie.Destroy()


def test_p42_pierwszy_wynik_to_nie_rekord(okno, monkeypatch):
    # Prawdziwe pisanie trwa, więc podstawiamy czas zamiast czekać.
    teraz = [1000.0]
    monkeypatch.setattr("time.monotonic", lambda: teraz[0])

    def przepisz(sekundy):
        okno.powtorz_lekcje()
        for koniec in range(1, len(okno.aktualny_wzor) + 1):
            okno.wejscie.SetValue(okno.aktualny_wzor[:koniec])
            if koniec == 1:
                teraz[0] += sekundy
        return okno.komunikat_pole.GetValue()

    pierwszy = przepisz(60)
    assert "Lekcja ukończona" in pierwszy and "rekord" not in pierwszy
    assert "Nowy rekord" in przepisz(30)


def test_p44_podrecznik_z_menu(okno, monkeypatch, tmp_path):
    import os
    otwarte = []
    monkeypatch.setattr(os, "startfile", otwarte.append)
    wyslij_menu(okno, okno_mod.ID_PODRECZNIK)
    assert otwarte == [str(tmp_path / "PODRECZNIK.html")]
    assert "Otwieram podręcznik" in okno.komunikat_pole.GetValue()


def test_p44_exe_ma_podrecznik():
    from pathlib import Path
    spec = Path(okno_mod.__file__).resolve().parents[1] / "NaukaPisaniaPubliczna.spec"
    assert "PODRECZNIK.md" in spec.read_text(encoding="utf-8")


def test_p46_znak_po_wlasnym_tekscie_nie_jest_bledem(okno):
    okno.wlasny_tekst(tekst="ala ma kota")
    okno.wejscie.SetValue("ala ma kota")
    wynik = okno.komunikat_pole.GetValue()
    mowione = []
    okno.wypowiedz = mowione.append
    okno.wejscie.AppendText("x")
    okno.wejscie.AppendText("y")
    assert mowione == ["Ctrl+R: powtórz, Ctrl+N: następna lekcja."]
    okno.wejscie.SetValue("ala ma kota")  # poprawienie nie kończy drugi raz
    assert len(mowione) == 1
    assert okno.komunikat_pole.GetValue() == wynik


def test_p46_enter_po_wlasnym_tekscie_powtarza_wynik(okno):
    przed = okno.wybor.GetSelection()
    okno.wlasny_tekst(tekst="ala ma kota")
    okno.wejscie.SetValue("ala ma kota")
    mowione = []
    okno.wypowiedz = mowione.append
    wcisnij_enter(okno)
    assert "Ćwiczenie własnego tekstu ukończone" in mowione[0]
    assert okno.wybor.GetSelection() == przed and okno.tryb_wlasny
    wyslij_menu(okno, okno_mod.ID_POWTORZ)
    assert okno.wejscie.GetValue() == "" and not okno.cwiczenie.ukonczone


def test_p46_celnosc_na_zywo_pamieta_poprawiony_blad(okno):
    okno.wejscie.SetValue("#")
    okno.cwiczenie.start -= 30
    okno.wejscie.SetValue(okno.aktualny_wzor[:10])
    assert "Celność: 90.0%" in okno.statyki_etykieta.GetLabel()


def test_p46_podsumowanie_mowi_liczby_po_polsku(okno):
    nazwa = LEKCJE[okno.wybor.GetSelection()][0]
    logika.zapisz_najlepszy_wynik(nazwa, 96.2, 105.7)
    wyslij_menu(okno, okno_mod.ID_PODSUMOWANIE)
    tekst = okno.komunikat_pole.GetValue()
    assert ("Najlepszy wynik tej lekcji: {}, celność 96,2%, prędkość "
            "105,7 znaku na minutę.".format(nazwa)) in tekst


def _sluchaj(okno):
    mowione = []
    okno.wypowiedz = mowione.append
    return mowione


def test_p47_koniec_tekstu_z_bledem_jest_ogloszony_raz(okno):
    w = okno.aktualny_wzor
    okno.wejscie.SetValue("#" + w[1:-1])
    mowione = _sluchaj(okno)
    okno.wejscie.AppendText(w[-1])
    assert len(mowione) == 1
    assert mowione[0].startswith("Koniec tekstu, ale jest w nim błąd.")
    assert "Ctrl+R" in mowione[0]
    okno.wejscie.AppendText("xy")
    assert len(mowione) == 1
    assert "Koniec tekstu" in okno.komunikat_pole.GetValue()
    assert not okno.cwiczenie.ukonczone
    okno.wejscie.SetValue(w)
    assert okno.cwiczenie.ukonczone


def test_p47_koniec_tekstu_mowi_tez_przy_cichym_pisaniu(okno):
    w = okno.aktualny_wzor
    okno.oglaszanie = "nic"
    mowione = _sluchaj(okno)
    okno.wejscie.SetValue("#" + w[1:-1])
    assert mowione == []
    okno.wejscie.AppendText(w[-1])
    assert len(mowione) == 1


def test_p47_ustawienia_mieszcza_sie_na_ekranie(okno, monkeypatch):
    import ustawienia as ust
    import ustawienia_okno

    class Ekran:
        def __init__(self, *a):
            pass

        @staticmethod
        def GetFromWindow(_):
            return 0

        def GetClientArea(self):
            return wx.Rect(0, 0, 1280, 672)

    monkeypatch.setattr(wx, "Display", Ekran)
    for skala in (100, 200, 300):
        ust.zmien(logika.sciezka_ustawien(), skala=skala)
        dialog = ustawienia_okno.UstawieniaOkno(okno)
        try:
            assert dialog.GetSize().height <= 672
            for przycisk in (dialog.zapisz_btn, dialog.anuluj_btn):
                assert przycisk.GetRect().bottom < dialog.GetClientSize().height
                assert przycisk.GetRect().right < dialog.GetClientSize().width
            assert dialog.cel_wybor.GetSize().height >= dialog.cel_wybor.GetCharHeight()
        finally:
            dialog.Destroy()


def test_p47_zapis_ustawien_zostawia_wynik_lekcji(okno):
    import ustawienia_okno
    okno.wejscie.SetValue(okno.aktualny_wzor.upper())
    assert not okno.cwiczenie.ukonczone
    dialog = ustawienia_okno.UstawieniaOkno(okno, okno.zastosuj_ustawienia)
    try:
        dialog.ignoruj_check.SetValue(True)
        dialog.zapisz()
        assert okno.cwiczenie.ukonczone
        assert "ukończona" in okno.komunikat_pole.GetValue()
        dialog.zapisz()
        assert okno.komunikat_pole.GetValue() == "Ustawienia zapisane."
    finally:
        dialog.Destroy()


def test_p47_cofniecie_to_nie_wklejanie(okno):
    tekst = okno.aktualny_wzor[:30]
    for znak in tekst:
        okno.wejscie.AppendText(znak)
    okno.cwiczenie.start -= 60
    okno.wejscie.Remove(0, 30)
    assert okno.cwiczenie.start is None
    okno.wejscie.Undo()
    assert okno.wejscie.GetValue() == tekst and not okno.cwiczenie.wklejono
    assert okno.cwiczenie.czas() >= 60
    okno.wczytaj_lekcje(okno.wybor.GetSelection())
    okno.wejscie.SetValue(tekst)  # nowe ćwiczenie: to już jest wklejanie
    assert okno.cwiczenie.wklejono


def test_p47_dyktando_nie_zdradza_bledu_i_pamieta_tryb(okno):
    okno._nowe_cwiczenie("ala ma kota", dyktando=True)
    mowione = _sluchaj(okno)
    for wpis, slowo in (("", "ala"), ("a", "ala"), ("xyz", "ala"),
                        ("xyz ", "ma"), ("ala ", "ma"), ("ala ma ko", "kota"),
                        ("ala ma kota ", "Koniec tekstu.")):
        okno.wejscie.ChangeValue(wpis)
        mowione.clear()
        okno.czytaj_dalej()
        assert mowione == [okno_mod.czytanie.kawalek(slowo)
                           if slowo != "Koniec tekstu." else slowo], wpis
    okno.wejscie.SetValue("")
    assert "Dyktando: pole jest puste." in okno.komunikat_pole.GetValue()


def test_p47_po_dyktandzie_podpowiedz_ctrl_y(okno):
    wyslij_menu(okno, okno_mod.ID_DYKTANDO)
    okno.wejscie.SetValue(okno.aktualny_wzor[:5])
    okno.enter_w_polu()
    mowione = _sluchaj(okno)
    okno.wejscie.AppendText("a")
    assert mowione == ["Enter: dalej, Ctrl+Y: powtórz dyktando."]
    okno.wczytaj_lekcje(0)
    okno.wejscie.SetValue(okno.aktualny_wzor)
    mowione.clear()
    okno.wejscie.AppendText("a")
    assert mowione == [okno_mod.PODPOWIEDZ]


def test_p47_pusty_wlasny_tekst_jest_powiedziany(okno):
    mowione = _sluchaj(okno)
    okno.wlasny_tekst(tekst="   ")
    assert mowione == ["Własny tekst anulowany, zostaję przy lekcji."]


class _MowcaP48:
    """Zapisuje mowę: (tekst, czy przerywa poprzedni)."""
    mowione = []

    def powiedz(self, tekst, przerwij=True):
        self.mowione.append((tekst, przerwij))
        return True

    def glos_windows(self):
        return None

    def odswiez(self):
        pass


@pytest.fixture
def nowe_okno(okno, monkeypatch):
    """Drugi start programu na tych samych danych, z podsłuchem mowy."""
    monkeypatch.setattr(okno_mod, "MOWIE", True)
    monkeypatch.setattr(okno_mod, "Mowca", _MowcaP48)
    monkeypatch.setattr(_MowcaP48, "mowione", [])
    okna = []

    def zrob():
        okna.append(okno_mod.GlowneOkno())
        return okna[-1], _MowcaP48.mowione
    yield zrob
    for o in okna:
        o.Destroy()


def _zalicz_p48(okno):
    nazwa, tekst = LEKCJE[okno.wybor.GetSelection()]
    logika.dodaj_rekord_historii({
        "data": "2026-12-22T10:00:00", "lekcja": nazwa, "czas_s": 30,
        "znaki": len(tekst), "bledy": 0, "celnosc": 100.0,
        "znaki_na_minute": 90.0})
    return nazwa


def test_p48_start_na_zaliczonej_nie_urywa_nazwy_lekcji(okno, nowe_okno):
    nazwa = _zalicz_p48(okno)
    _, mowione = nowe_okno()
    assert len(mowione) == 2
    assert mowione[0][0].startswith("Lekcja: " + nazwa) and mowione[0][1]
    assert mowione[1][0].startswith("Ta lekcja jest już zaliczona")
    assert not mowione[1][1]


def test_p48_pierwszy_start_milczy_do_pytania(nowe_okno):
    drugie, mowione = nowe_okno()
    assert mowione == []
    assert drugie.mowa is True
    drugie.powtorz_komunikat()
    assert mowione[0][0].startswith("Lekcja: ")


def test_p48_f5_powtarza_to_co_bylo_slychac(okno):
    mowione = _sluchaj(okno)
    okno.wejscie.SetValue(",")
    wyslij_menu(okno, okno_mod.ID_POWTORZ_KOMUNIKAT)
    assert len(mowione) == 2 and mowione[0] == mowione[1]
    assert "przecinek" in mowione[1]


def test_p48_po_lekcji_nie_mowi_o_udanym_zapisie(okno, monkeypatch):
    mowione = _sluchaj(okno)
    okno.wejscie.SetValue(okno.aktualny_wzor)
    assert "Postęp zapisany" in okno.komunikat_pole.GetValue()
    assert "ukończona" in mowione[-1] and "Postęp zapisany" not in mowione[-1]
    okno.powtorz_lekcje()
    monkeypatch.setattr(logika, "zapisz_wynik_sesji", lambda wpis: False)
    okno.wejscie.SetValue(okno.aktualny_wzor)
    assert "Nie udało się zapisać" in mowione[-1]


def test_p48_dyktando_mowi_dwa_bledy_reszta_w_polu(okno):
    mowione = _sluchaj(okno)
    wyslij_menu(okno, okno_mod.ID_DYKTANDO)
    okno.cwiczenie.wzorzec = "ala ma kota i psa"
    okno.wejscie.SetValue("alx mx kotx i psa")
    okno.zakoncz_dyktando()
    pole = okno.komunikat_pole.GetValue()
    assert pole.count("wpisano") == 3 and "Pozostałe" not in pole
    assert mowione[-1].count("wpisano") == 2
    assert "Pozostałe błędy są w polu Komunikat." in mowione[-1]
    assert mowione[-1].endswith("Ctrl+Y: powtórz dyktando.")


def test_p49_ctrl_e_kasuje_od_bledu_i_mowi_co_dalej(okno):
    okno.wlasny_tekst(tekst="ala ma kota i psa")
    mowione = _sluchaj(okno)
    okno.wejscie.SetValue("ala a kota")
    wyslij_menu(okno, okno_mod.ID_COFNIJ)
    assert okno.wejscie.GetValue() == "ala "
    assert okno.wejscie.GetInsertionPoint() == 4
    assert mowione[-1] == "Cofnięte do błędu. Dalej: ma."
    okno.wejscie.SetValue("ala ma kota i psa")
    assert okno.cwiczenie.ukonczone


def test_p49_ctrl_e_bez_bledu_i_po_koncu_nic_nie_kasuje(okno):
    okno.wlasny_tekst(tekst="ala ma")
    mowione = _sluchaj(okno)
    okno.wejscie.SetValue("ala")
    wyslij_menu(okno, okno_mod.ID_COFNIJ)
    assert okno.wejscie.GetValue() == "ala"
    assert mowione[-1] == "W tekście nie ma błędu."
    okno.wejscie.SetValue("ala ma")
    okno.wejscie.SetValue("ala max")
    wyslij_menu(okno, okno_mod.ID_COFNIJ)
    assert okno.wejscie.GetValue() == "ala max"
    assert "skończone" in mowione[-1]


def test_p49_ctrl_e_nadmiar_znakow_konczy_lekcje(okno):
    okno.wejscie.SetValue("")
    wzor = okno.aktualny_wzor
    okno.wejscie.SetValue(wzor + "x")
    assert not okno.cwiczenie.ukonczone
    wyslij_menu(okno, okno_mod.ID_COFNIJ)
    assert okno.wejscie.GetValue() == wzor and okno.cwiczenie.ukonczone
    assert okno.komunikat_pole.GetValue().startswith("Lekcja ukończona")


def test_p49_ctrl_e_nie_zdradza_bledu_w_dyktandzie(okno):
    wyslij_menu(okno, okno_mod.ID_DYKTANDO)
    mowione = _sluchaj(okno)
    okno.wejscie.SetValue("##")
    wyslij_menu(okno, okno_mod.ID_COFNIJ)
    assert okno.wejscie.GetValue() == "##"
    assert "Enterze" in mowione[-1]


def test_p49_f4_po_opuszczonej_literze_mowi_miejsce_a_nie_liczbe(okno):
    okno.wlasny_tekst(tekst="ala ma kota i psa")
    okno.wejscie.SetValue("ala a kota i")
    mowione = _sluchaj(okno)
    wyslij_menu(okno, okno_mod.ID_STAN)
    assert mowione[-1] == ("Wpisano 12 z 17 znaków. Ma być m, jest a. "
                           "Pozycja 5. Ctrl+E cofa do błędu.")
    okno.wejscie.SetValue("ala")
    wyslij_menu(okno, okno_mod.ID_STAN)
    assert mowione[-1] == "Wpisano 3 z 17 znaków. Bez błędu."


def test_f4_pusty_pole_w_trybie_czasowym_bez_podwojnej_spacji(okno):
    """F4 przy pustym polu w trybie na czas: jedna spacja przed 'Czas:'."""
    wyslij_menu(okno, okno_mod.ID_CAS_60)
    okno.wejscie.SetValue("")
    mowione = _sluchaj(okno)
    wyslij_menu(okno, okno_mod.ID_STAN)
    komunikat = mowione[-1]
    assert komunikat.startswith("Wpisano 0 z ")
    assert ". Czas: pozostało" in komunikat
    assert "  " not in komunikat


def test_p49_przypomina_o_przeoczonym_bledzie_co_10_znakow(okno):
    okno.wlasny_tekst(tekst="ala ma kota i psa oraz mały dom w lesie")
    mowione = _sluchaj(okno)
    for i in range(1, 27):
        okno.wejscie.SetValue("alx ma kota i psa oraz mały"[:i])
    nadal = [m for m in mowione if m.startswith("Nadal błąd na pozycji 3.")]
    assert len(nadal) == 2 and len(mowione) == 3
    okno.oglaszanie = "nic"
    okno.wejscie.SetValue("alx ma kota i psa oraz mały dom w le")
    assert len(mowione) == 3


def _przepisz(okno, sekundy=20):
    """Pisze cały tekst po kawałku, żeby nie wyglądał na wklejony."""
    wzor = okno.aktualny_wzor
    for i in range(1, len(wzor), 15):
        okno.wejscie.SetValue(wzor[:i])
    okno.cwiczenie.start -= sekundy
    okno.wejscie.SetValue(wzor)


def test_p50_wynik_mowi_czy_lekcja_jest_zaliczona(okno):
    mowione = _sluchaj(okno)
    _przepisz(okno)
    assert mowione[-1].startswith("Lekcja ukończona i zaliczona! Celność 100%")
    okno.powtorz_lekcje()
    okno.cwiczenie.bledy = {"a": len(okno.aktualny_wzor) // 2}
    _przepisz(okno)
    assert mowione[-1].startswith("Koniec. Celność ")
    assert "do zaliczenia 95%" in mowione[-1][:40]


def test_p50_na_czas_i_wklejone_nie_mowia_o_zaliczeniu(okno):
    mowione = _sluchaj(okno)
    okno.start_tryb_czasowy(limit=60)
    okno.wejscie.SetValue(okno.aktualny_wzor)
    assert "zalicz" not in mowione[-1]
    okno.wczytaj_lekcje(0)
    okno.wejscie.SetValue("")
    okno.cwiczenie.wklejono = True
    okno.wejscie.SetValue(okno.aktualny_wzor)
    assert "wklejony" in mowione[-1] and "zalicz" not in mowione[-1]


def test_p50_cel_dnia_jest_ogloszony_raz(okno):
    import datetime
    cel = 60 * okno_mod.ust.cel_minut(logika.wczytaj_ustawienia())
    logika.dodaj_rekord_historii({
        "data": datetime.datetime.now().isoformat(timespec="seconds"),
        "lekcja": "Inna", "czas_s": cel - 5, "znaki": 10, "bledy": 0,
        "celnosc": 100.0, "znaki_na_minute": 90.0})
    mowione = _sluchaj(okno)
    ile = []
    for _ in range(2):
        _przepisz(okno)
        ile.append("Cel na dziś osiągnięty." in mowione[-1])
        okno.powtorz_lekcje()
    assert ile == [True, False]


def test_p51_f6_literuje_nastepne_slowo(okno):
    okno.wlasny_tekst(tekst="nad rzeką żuk")
    mowione = _sluchaj(okno)
    wyslij_menu(okno, okno_mod.ID_LITERUJ)
    okno.wejscie.SetValue("nad")
    wyslij_menu(okno, okno_mod.ID_LITERUJ)
    assert mowione[0] == "n, a, d"
    assert mowione[-1] == "spacja, r, z, e, k, a z ogonkiem"
    okno.wejscie.SetValue("nad rzeką żuk")
    wyslij_menu(okno, okno_mod.ID_LITERUJ)
    assert mowione[-1] == "Koniec tekstu."


def test_p51_f6_w_dyktandzie_nie_zdradza_bledu(okno):
    wyslij_menu(okno, okno_mod.ID_DYKTANDO)
    okno.cwiczenie.wzorzec = "ala ma kota"
    mowione = _sluchaj(okno)
    okno.wejscie.SetValue("xxx ")
    wyslij_menu(okno, okno_mod.ID_LITERUJ)
    assert mowione[-1] == "m, a"


def test_p52_po_niepoprawionym_bledzie_znaki_sie_nie_licza(okno):
    mowione = _sluchaj(okno)
    okno.start_tryb_czasowy(limit=60)
    wzor = okno.aktualny_wzor
    okno.wejscie.SetValue(wzor[:9])
    okno.wejscie.SetValue(wzor[:9] + "#")
    okno.wejscie.SetValue(wzor[:9] + "#" * 12)
    okno.cwiczenie.start -= 100
    okno._on_timer(None)
    assert "Wpisano 9 z" in mowione[-1]
    assert "Tekst od błędu na pozycji 10 się nie liczy." in mowione[-1]
    assert logika.wczytaj_historie()[-1]["znaki"] == 9
    okno.start_tryb_czasowy(limit=60)
    okno.wejscie.SetValue(okno.aktualny_wzor[:9])
    okno.cwiczenie.start -= 100
    okno._on_timer(None)
    assert "Wpisano 9 z" in mowione[-1] and "nie liczy" not in mowione[-1]


def test_p53_start_z_uszkodzonymi_plikami(okno, tmp_path):
    nazwa = LEKCJE[7][0]
    for i in range(3):
        logika.dodaj_rekord_historii({
            "lekcja": nazwa, "celnosc": 97.0 + i,
            "znaki_na_minute": 100.0, "znaki": 50, "czas_s": 30.0})
    (tmp_path / "wyniki.json").write_bytes(b'{"G')
    (tmp_path / "ustawienia.json").write_bytes(b'{"skala": 1')
    nowe = okno_mod.GlowneOkno()
    try:
        assert nowe.wybor.GetSelection() == 7
        tekst = nowe.komunikat_pole.GetValue()
        assert tekst.startswith("Lekcja: ")
        assert "Plik ustawień był uszkodzony" in tekst
        assert "Z historii wrócił 1 rekord." in tekst
        assert nowe.do_powtorzenia == tekst
    finally:
        nowe.Destroy()
    assert (tmp_path / "ustawienia.json.uszkodzony").read_bytes() == b'{"skala": 1'
    assert logika.wczytaj_wyniki()[nazwa] == (99.0, 100.0)
    nowe = okno_mod.GlowneOkno()
    try:
        assert "uszkodz" not in nowe.komunikat_pole.GetValue()
    finally:
        nowe.Destroy()


@pytest.fixture
def brajl(okno, monkeypatch):
    """Prawdziwy Mowca okna z podstawionym czytnikiem: (mowa, brajl)."""
    slowa, pola = [], []

    class Wyjscie:
        def output(self, tekst, interrupt=False):
            slowa.append(tekst)

        def braille(self, tekst):
            pola.append(tekst)

    monkeypatch.setattr(okno_mod, "MOWIE", True)
    okno.mowa = True
    okno.mowca = okno_mod.Mowca(Wyjscie)
    return slowa, pola


def test_p55_lekcja_na_brajlu_a_dyktando_nie_zdradza_tekstu(okno, brajl):
    slowa, pola = brajl
    okno.wczytaj_lekcje([n for n, _ in LEKCJE].index("Krótkie słowa"))
    wyslij_menu(okno, okno_mod.ID_CZYTAJ_WZORZEC)
    assert okno.aktualny_wzor in pola[-1]
    del slowa[:], pola[:]
    wyslij_menu(okno, okno_mod.ID_DYKTANDO)
    slowo = okno.aktualny_wzor.split()[0]
    for numer in (okno_mod.ID_CZYTAJ_WZORZEC, okno_mod.ID_CZYTAJ_DALEJ,
                  okno_mod.ID_LITERUJ):
        wyslij_menu(okno, numer)
    assert len(slowa) == 5 and slowo in slowa[1] and slowo in slowa[3]
    assert len(pola) == 1 and pola[0].startswith("Dyktando: ")
    okno.wczytaj_lekcje(0)
    assert pola[-1].startswith("Lekcja: ")


def test_p55_dyktando_z_poziomami_tylko_glosem(okno, brajl, monkeypatch):
    import dyktando_okno
    slowa, pola = brajl
    monkeypatch.setattr(dyktando_okno.OknoDyktanda, "ShowModal",
                        lambda dialog: dialog.powiedz("sekret"))
    wyslij_menu(okno, okno_mod.ID_DYKTANDO_POZIOMY)
    assert "sekret" in slowa
    assert not any("sekret" in p for p in pola)
    okno.wczytaj_lekcje(0)
    assert pola[-1].startswith("Lekcja: ")


def test_p55_niezapisany_postep_jest_na_poczatku(okno, brajl, monkeypatch):
    slowa, pola = brajl
    monkeypatch.setattr(logika, "zapisz_wynik_sesji", lambda wpis: False)
    okno.wczytaj_lekcje(0)
    okno.wejscie.SetValue(okno.aktualny_wzor)
    assert slowa[-1].startswith("Nie udało się zapisać postępu. ")
    assert slowa[-1].count("Nie udało się") == 1
    assert okno.komunikat_pole.GetValue().startswith("Nie udało się zapisać")
    assert pola[-1].startswith("Nie udało się zapisać postępu.")


def _p54_wybierz(okno, monkeypatch, nazwa):
    """Ctrl+F; okno od razu się zamyka z wybraną lekcją o tej nazwie."""
    import spis_lekcji_okno
    otwarte = []

    def pokaz(dialog):
        otwarte.append(dialog)
        dialog.wybrana = nazwa

    monkeypatch.setattr(spis_lekcji_okno.OknoSpisuLekcji, "ShowModal", pokaz)
    wyslij_menu(okno, okno_mod.ID_ZNAJDZ_LEKCJE)
    assert len(otwarte) == 1


def test_p54_wybrana_lekcja_sie_wczytuje(okno, monkeypatch):
    okno.wczytaj_lekcje(1)
    okno.wejscie.SetValue(okno.aktualny_wzor[:2])
    _p54_wybierz(okno, monkeypatch, LEKCJE[5][0])
    assert okno.wybor.GetSelection() == 5
    assert (okno.aktualny_wzor, okno.wejscie.GetValue()) == (LEKCJE[5][1], "")


@pytest.mark.parametrize("nazwa", [None, "Lekcji o tej nazwie nie ma"])
def test_p54_zamkniecie_nie_przerywa_cwiczenia(okno, monkeypatch, nazwa):
    okno.wczytaj_lekcje(1)
    okno.wejscie.SetValue(okno.aktualny_wzor[:2])
    _p54_wybierz(okno, monkeypatch, nazwa)
    assert okno.wybor.GetSelection() == 1
    assert okno.wejscie.GetValue() == okno.aktualny_wzor[:2]


def test_p54_okno_dostaje_biezaca_lekcje_i_historie(okno, monkeypatch):
    import spis_lekcji_okno
    dostalo = {}
    prawdziwe = spis_lekcji_okno.OknoSpisuLekcji.__init__

    def init(self, rodzic, powiedz, historia, lekcje, biezaca=None, **reszta):
        dostalo.update(historia=historia, lekcje=lekcje, biezaca=biezaca,
                       dzial=reszta["dzial"](lekcje[0][0]))
        prawdziwe(self, rodzic, powiedz, historia, lekcje, biezaca=biezaca, **reszta)

    monkeypatch.setattr(spis_lekcji_okno.OknoSpisuLekcji, "__init__", init)
    okno.wczytaj_lekcje(2)
    logika.dodaj_rekord_historii({"lekcja": LEKCJE[0][0], "celnosc": 99.0})
    _p54_wybierz(okno, monkeypatch, None)
    assert dostalo["biezaca"] == LEKCJE[2][0]
    assert dostalo["lekcje"] == LEKCJE
    assert dostalo["historia"][-1]["lekcja"] == LEKCJE[0][0]
    assert dostalo["dzial"] == ("1. Klawisze", "Pierwsze klawisze")


def test_p57_caps_lock_i_uklad_przy_bledzie(okno, monkeypatch):
    import stan_klawiatury as sk
    mowione = []
    okno.wypowiedz = mowione.append
    okno.wlasny_tekst(tekst="ala mąka")
    monkeypatch.setattr(sk, "caps_lock", lambda: True)
    okno.wejscie.SetValue("A")
    assert mowione[-1].startswith(sk.CAPS + " Ma być a, jest ")
    assert okno.komunikat_pole.GetValue().startswith(sk.CAPS)
    ile = len(mowione)
    okno.wejscie.SetValue("AL")  # ten sam błąd: rada tylko raz
    assert len(mowione) == ile
    monkeypatch.setattr(sk, "caps_lock", lambda: False)
    monkeypatch.setattr(sk, "uklad_polski", lambda: False)
    okno.wejscie.SetValue("ala m")
    okno.wejscie.SetValue("ala ma")
    assert mowione[-1].startswith(sk.UKLAD + " Ma być ")


def test_p57_uklad_na_poczatku_lekcji(okno, monkeypatch):
    import stan_klawiatury as sk
    nazwy = [n for n, _ in LEKCJE]
    monkeypatch.setattr(sk, "uklad_polski", lambda: False)
    okno.wczytaj_lekcje(nazwy.index("Polskie znaki"))
    assert okno.komunikat_pole.GetValue().endswith(sk.UKLAD)
    okno.wczytaj_lekcje(nazwy.index("Cyfry"))
    assert okno.komunikat_pole.GetValue().endswith("F2 go czyta.")


def test_p57_dyktando_nie_podpowiada(okno, monkeypatch):
    import stan_klawiatury as sk
    monkeypatch.setattr(sk, "caps_lock", lambda: True)
    okno.start_dyktando()
    okno.wejscie.SetValue(okno.aktualny_wzor[0].swapcase())
    assert okno.komunikat_pole.GetValue() == "Dyktando: wpisano 1 znaków."


def test_f5_zachowuje_blad_mimo_cichej_aktualizacji(okno, monkeypatch):
    okno.wejscie.SetValue("#")
    blad = okno.do_powtorzenia
    assert "Pozycja 1" in blad
    okno.wejscie.SetValue("#" + okno.aktualny_wzor[1])
    assert okno.do_powtorzenia == blad
    wypowiedzi = []
    monkeypatch.setattr(okno, "wypowiedz", wypowiedzi.append)
    okno.powtorz_komunikat()
    assert wypowiedzi == [blad]


def test_nie_gra_poprawnego_znaku_gdy_pozostaje_blad(okno, monkeypatch):
    sygnaly = []
    monkeypatch.setattr(dzwieki, "kazdy_znak_dzwieki", lambda: True)
    monkeypatch.setattr(dzwieki, "bledny_znak", lambda: sygnaly.append("blad"))
    monkeypatch.setattr(dzwieki, "poprawny_znak", lambda: sygnaly.append("dobry"))
    okno.wejscie.SetValue("#")
    okno.wejscie.SetValue("#" + okno.aktualny_wzor[1])
    assert sygnaly == ["blad"]


def test_proba_mowy_pokazuje_blad_i_nie_zmienia_lekcji(okno, monkeypatch):
    monkeypatch.setattr(okno_mod, "MOWIE", True)
    okno.mowa = True
    przed = okno.wybor.GetSelection()
    monkeypatch.setattr(okno.mowca, "powiedz", lambda *a, **k: False)
    okno.sprawdz_mowe()
    assert "Nie udało się przekazać" in okno.komunikat_pole.GetValue()
    assert okno.wybor.GetSelection() == przed
