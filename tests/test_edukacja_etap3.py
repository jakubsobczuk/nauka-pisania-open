"""Regresje etapu edukacyjnego: profile, kursy, diagnoza i import."""

import json
from datetime import date

import pytest
import wx

import dzwieki
import edukacja as e
import edukacja_okno as okienka
import klawiatura_widok
import lekcje
import logika
import main
import moje_lekcje
import okno as okno_mod
import profile_ucznia as p
import start_okno
import ustawienia


def wpis(nazwa="Lekcja", data="2026-12-24T10:00:00", czas=120,
         celnosc=100, znaki=50, bledy=None):
    return {"lekcja": nazwa, "data": data, "czas_s": czas,
            "celnosc": celnosc, "znaki_na_minute": 80, "znaki": znaki,
            "bledy_znaki": bledy or {}}


def test_profile_legacy_bez_migracji(tmp_path):
    plik = tmp_path / "wyniki.jsonl"
    plik.write_text("stare dane", encoding="utf-8")
    profil = p.Profile(tmp_path)
    assert profil.katalog() == tmp_path
    ident = profil.dodaj("Uczeń A")
    profil.wybierz(ident)
    assert profil.katalog() != tmp_path
    assert profil.katalog().parent == tmp_path / "profile"
    assert plik.read_text(encoding="utf-8") == "stare dane"
    assert p.Profile(tmp_path).aktywny == ident
    profil.wybierz(p.DOMYSLNY)
    assert p.Profile(tmp_path).katalog() == tmp_path


def test_profile_walidacja_i_awaria(tmp_path, monkeypatch):
    profil = p.Profile(tmp_path)
    ident = profil.dodaj("../../Uczeń")
    assert profil.katalog(ident).is_relative_to(tmp_path / "profile")
    with pytest.raises(p.BladProfilu):
        profil.dodaj("../../uczeń")
    with pytest.raises(p.BladProfilu):
        profil.wybierz("../zly")
    stare = profil.plik.read_bytes()
    monkeypatch.setattr(logika, "zapis_atomicski", lambda *a: False)
    with pytest.raises(p.BladProfilu):
        profil.wybierz(ident)
    assert profil.aktywny == p.DOMYSLNY
    assert profil.plik.read_bytes() == stare


def test_uszkodzona_lista_nie_jest_nadpisana(tmp_path):
    plik = tmp_path / p.PLIK
    plik.write_text('{"wersja":1,"profile":{"../": "X"},"aktywny":"../"}')
    dane = plik.read_bytes()
    profil = p.Profile(tmp_path)
    assert profil.blad
    with pytest.raises(p.BladProfilu):
        profil.dodaj("Nowy")
    assert plik.read_bytes() == dane


@pytest.mark.parametrize("a,b,ile", [
    ("abc", "abc", 0), ("abc", "ab", 1), ("abc", "xabc", 1),
    ("abc", "axc", 1), ("", "abc", 3)])
def test_odleglosc(a,b,ile):
    assert e.odleglosc(a,b) == ile


def test_diagnoza_rozroznia_poziomy():
    assert e.diagnoza([])[0] == "brak"
    assert e.diagnoza([(100, 160)]*3)[0] == "zaawansowany"
    assert e.diagnoza([(92, 80)]*3)[0] == "sredni"
    assert e.diagnoza([(100, 200), (100,200), (60,200)])[0] == "podstawowy"
    assert e.wynik_proby("abcd", "", 0)[0] == 0
    assert e.wynik_proby("abc", "abc", 3) == (100, 60)
    assert e.wynik_proby("abc", "ab", 3)[0] < 100


@pytest.mark.parametrize("kurs", list(e.KURSY))
def test_kursy_maja_unikalne_teksty_i_prawidlowe_klawisze(kurs):
    lista = e.cwiczenia(kurs)
    assert len(lista) >= 4
    assert len({c.nazwa for c in lista}) == len(lista)
    from cwiczenia_adaptacyjne import jak_wpisac
    assert all(jak_wpisac(z) for c in lista for z in c.tekst)
    h = [wpis(lista[0].nazwa, znaki=len(lista[0].tekst))]
    assert e.plan_kursu(h, kurs)[0] == lista[1]
    h[0]["wklejony"] = True
    assert e.plan_kursu(h, kurs)[0] == lista[0]


def test_wybor_kursu():
    assert e.kurs_dla({"reka":"lewa", "kurs_edukacyjny":"kod"}) == "lewa"
    assert e.kurs_dla({"kurs_edukacyjny":"kod"}) == "kod"
    assert e.kurs_dla({"typ_ucznia":"dziecko"}) == "dziecko"
    assert e.kurs_dla({"poziom_edukacyjny":"sredni"}) == "dorosly"
    assert e.kurs_dla({"poziom_edukacyjny":"zaawansowany"}) == "zaawansowany"


def test_trudne_pary_wchodza_do_planu():
    h = [wpis("Lekcja", bledy={"a": 5})]
    lista = [("Lekcja", "asdf asdf ab")]
    pary = e.trudne_pary(h, lista)
    assert pary and pary[0] == "as"
    assert e.plan_indywidualny(h, lista, {})[0].nazwa.startswith("Trudna para")
    assert not any(c.nazwa.startswith("Trudna para") for c in
                   e.plan_indywidualny(h, lista, {"reka":"prawa"}))


def test_cele_respektuja_kalendarz_i_odrzucaja_wklejone():
    h = [wpis(data="2026-12-21T09:00:00", czas=600),
         wpis(data="2026-12-10T09:00:00", czas=1200),
         wpis(data="2026-11-30T09:00:00", czas=999),
         wpis(data="2026-12-25T09:00:00", czas=999),
         dict(wpis(), wklejony=True)]
    assert e.cele(h, date(2026,12,24)) == (600, 1800)
    opis = e.opis_celow(h, {"cel_tygodniowy": 30, "cel_miesieczny": 120},
                       date(2026,12,24))
    assert "33%" in opis and "25%" in opis


def test_import_atomowy(tmp_path):
    plik, cel = tmp_path/"kurs.txt", tmp_path/"moje.txt"
    plik.write_text("Własna A|ala ma kota\nWłasna B|dwa dni\n", encoding="utf-8")
    nowe, _ = e.importuj_kurs(plik, cel)
    assert len(nowe) == 2 and moje_lekcje.wczytaj(cel) == nowe
    przed = cel.read_bytes()
    plik.write_text("Własna C|dom\nWłasna A|las\n", encoding="utf-8")
    assert not e.importuj_kurs(plik, cel)[0]
    assert cel.read_bytes() == przed
    plik.write_text("Własna C|dom\nlinia bez separatora\n", encoding="utf-8")
    assert not e.importuj_kurs(plik, cel)[0]
    assert cel.read_bytes() == przed


def test_raport_profile_osobno(tmp_path):
    profil = p.Profile(tmp_path)
    a = profil.dodaj("Anna")
    b = profil.dodaj("Bartek")
    for ident, wynik in [(a, 90), (b, 70)]:
        kat = profil.katalog(ident)
        kat.mkdir(parents=True)
        (kat / logika.NAZWA_PLIKU_HISTORII).write_text(
            json.dumps(wpis(celnosc=wynik))+"\n", encoding="utf-8")
    raport = okienka.raport_profili(profil)
    a_start, b_start = raport.index("Profil: Anna"), raport.index("Profil: Bartek")
    assert "90.0%" in raport[a_start:b_start]
    assert "70.0%" in raport[b_start:]
    assert profil.aktywny == p.DOMYSLNY


def test_podpowiedz_jednej_reki():
    opis = klawiatura_widok.wskazowka("Ą", False, "lewa")
    assert "wygodny palec" in opis and "prawy Shift" not in opis
    assert {"lewy Shift", "prawy Shift"} <= klawiatura_widok.aktywne_klawisze("A", False, "prawa")


@pytest.fixture(scope="module")
def app():
    return wx.App.Get() or wx.App(False)


@pytest.fixture
def ramka(app, tmp_path, monkeypatch):
    monkeypatch.setattr(dzwieki, "WYCISZ", True)
    monkeypatch.setattr(okno_mod, "MOWIE", False)
    logika.ustaw_katalog_danych(tmp_path)
    frame = okno_mod.GlowneOkno()
    okna = [frame]
    yield okna
    okna[0].timer.Stop()
    okna[0].Destroy()
    wx.Yield()
    lekcje.dolacz_wlasne(tmp_path / "nieistniejacy.txt")
    logika.ustaw_katalog_danych(None)


def test_zmiana_profilu_izoluje_dane(ramka, tmp_path, monkeypatch):
    profil = p.Profile(tmp_path)
    ident = profil.dodaj("Drugi")
    ustawienia.zmien(logika.sciezka_ustawien(), typ_ucznia="dziecko")
    ramka[0].wejscie.SetValue(ramka[0].aktualny_wzor)
    assert logika.wczytaj_historie()
    monkeypatch.setattr(wx, "CallAfter", lambda *a, **k: None)
    monkeypatch.setattr(wx.Frame, "Show", lambda self, show=True: True)
    assert main.przelacz_profil(profil, ramka, ident, lambda i: None)
    assert logika._katalog_baza() == profil.katalog(ident)
    assert not logika.wczytaj_historie()
    assert logika.wczytaj_ustawienia()["typ_ucznia"] == "dorosly"
    assert main.przelacz_profil(profil, ramka, p.DOMYSLNY, lambda i: None)
    assert logika.wczytaj_historie()
    assert logika.wczytaj_ustawienia()["typ_ucznia"] == "dziecko"


def test_centrum_uruchamia_kurs(ramka, monkeypatch):
    okno = ramka[0]
    def wybierz(dialog):
        dialog.wybrana = "kurs"
        return wx.ID_OK
    monkeypatch.setattr(start_okno.OknoNawigacji, "ShowModal", wybierz)
    okno.centrum_nauki()
    assert okno.plan and okno.plan[0].nazwa.startswith("Kurs Palce")
    # Nie zapisujemy wyniku z wklejenia jako zaliczonego kursu.
    for i in range(len(okno.aktualny_wzor)):
        okno.wejscie.SetValue(okno.aktualny_wzor[:i+1])
    assert logika.wczytaj_historie()[-1]["lekcja"].startswith("Kurs Palce")


def test_okno_diagnozy_i_paste(ramka):
    sek = [0]
    with okienka.OknoDiagnozy(ramka[0], ("systemowy", 100), zegar=lambda: sek[0]) as dialog:
        dialog.wejscie.SetValue(e.PROBY[0])
        dialog.dalej()
        assert not dialog.wyniki and dialog.wejscie.GetValue() == ""
        for wzor in e.PROBY:
            for i in range(len(wzor)):
                sek[0] += 1
                dialog.wejscie.SetValue(wzor[:i+1])
            dialog.dalej()
        assert dialog.wynik and dialog.wynik[1] == 100
        assert dialog.GetEscapeId() == wx.ID_CANCEL


@pytest.mark.parametrize("skala", [100, 300])
def test_preferencje_natywne_i_zapis(ramka, skala):
    with okienka.OknoPreferencji(ramka[0], ustawienia.domyslne(),
                                ("systemowy", skala)) as dialog:
        for pole in dialog.pola.values():
            assert isinstance(pole.GetPrevSibling(), wx.StaticText)
        dialog.pola["reka"].SetSelection(1)
        dialog.zapisz()
        assert dialog.wynik["reka"] == "lewa"
        assert dialog.GetEscapeId() == wx.ID_CANCEL


def test_zestawy_quizu():
    assert set(e.QUIZ) == {"Windows", "NVDA", "Word", "Excel"}
    assert all(len(set(pytanie[1:])) == 3 for zestaw in e.QUIZ.values() for pytanie in zestaw)


@pytest.mark.parametrize("wklejone", [False, True])
@pytest.mark.parametrize("gra", [False, True])
def test_migawka_zachowuje_filtrowanie_i_nie_jest_globalnym_cache(wklejone, gra):
    import statystyki as s
    h = [wpis(), dict(wpis(), wklejony=True), dict(wpis(), tryb="klawiatura"),
         {"celnosc": -1}, None]
    mig = s.migawka(h)
    assert s.poprawne_wpisy(mig, wklejone, gra) == s.poprawne_wpisy(h, wklejone, gra)
    h.append(wpis())
    assert len(s.poprawne_wpisy(s.migawka(h), wklejone, gra)) == 1 + len(
        s.poprawne_wpisy(mig, wklejone, gra))
