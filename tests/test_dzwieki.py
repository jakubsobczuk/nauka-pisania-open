"""Testy dźwięków zwrotnych (dzwieki.py).

Winsound jest wyciszany przez flagę WYCISZ lub podstawianą warstwę
rejestrującą, więc testy nie wydają dźwięku na maszynie testowej.
"""

import time as _time

import dzwieki
import logika


class Rejestr:
    """Zastępuje winsound i zapisuje wywołania Beep."""

    def __init__(self):
        self.beepy = []

    def Beep(self, frequency, duration):
        self.beepy.append((frequency, duration))


def _czekaj(rejestr, oczekiwana_liczba, limit=2.0):
    """Czeka na wątek dźwięku w tle: czy rejestr ma już tyle sygnałów?

    Dźwięki grają jako wątek, więc sygnał nie trafia od razu do rejestru;
    ten helper czeka najwyżej `limit` sekund i zwraca True, gdy doczekał.
    """
    koniec = _time.monotonic() + limit
    while _time.monotonic() < koniec:
        if len(rejestr.beepy) >= oczekiwana_liczba:
            return True
        _time.sleep(0.01)
    return False


def test_wycisz_niszczy_bezwzglednie(monkeypatch):
    """WYCISZ=True: żadnego Beep nawet przy włączonych dźwiękach."""
    rejestr = Rejestr()
    monkeypatch.setattr(dzwieki, "winsound", rejestr)
    monkeypatch.setattr(dzwieki, "WYCISZ", True)
    dzwieki.poprawny_znak()
    dzwieki.bledny_znak()
    dzwieki.ukonczenie()
    assert rejestr.beepy == []


def test_brazy_trafia_do_winsound(monkeypatch):
    """Przy WYCISZ=False sygnały trafiają do warstwy winsound."""
    rejestr = Rejestr()
    monkeypatch.setattr(dzwieki, "winsound", rejestr)
    monkeypatch.setattr(dzwieki, "WYCISZ", False)
    dzwieki.poprawny_znak()
    assert _czekaj(rejestr, 1)
    assert rejestr.beepy == [(dzwieki.CZESTOTLIWOSC_POPRAWNY,
                              dzwieki.CZAS_POPRAWNY)]
    dzwieki.bledny_znak()
    assert _czekaj(rejestr, 2)
    assert rejestr.beepy[-1] == (dzwieki.CZESTOTLIWOSC_BLEDNY,
                                  dzwieki.CZAS_BLEDNY)
    dzwieki.ukonczenie()
    assert _czekaj(rejestr, 2 + len(dzwieki.TONY_UKONCZENIA))
    assert rejestr.beepy[-len(dzwieki.TONY_UKONCZENIA):] == list(
        dzwieki.TONY_UKONCZENIA)


def test_bledny_sygnal_nizszy_niz_poprawny():
    """Błąd musi być słyszalnie inny niż poprawny znak (niższy ton)."""
    assert dzwieki.CZESTOTLIWOSC_BLEDNY < dzwieki.CZESTOTLIWOSC_POPRAWNY


def test_dzwieki_wylaczone_w_ustawieniach_cisza(monkeypatch, tmp_path):
    """Ustawienie dzwieki=False wycisza wszystkie sygnały."""
    logika.ustaw_katalog_danych(tmp_path)
    logika.zapisz_ustawienia({"dzwieki": False})
    rejestr = Rejestr()
    monkeypatch.setattr(dzwieki, "winsound", rejestr)
    monkeypatch.setattr(dzwieki, "WYCISZ", False)
    dzwieki.poprawny_znak()
    dzwieki.bledny_znak()
    dzwieki.ukonczenie()
    assert rejestr.beepy == []
    logika.ustaw_katalog_danych(None)


def test_kazdy_znak_domyślnie_tylko_bledy(monkeypatch, tmp_path):
    """Domyślnie sygnał tylko przy błędzie: kazdy_znak=False."""
    logika.ustaw_katalog_danych(tmp_path)
    assert dzwieki.kazdy_znak_dzwieki() is False
    logika.ustaw_katalog_danych(None)


def test_wyciszenie_niszczy_awarie_winsound(monkeypatch):
    """Brak karty dźwiękowej (RuntimeError) nie przerywa programu."""

    class Awaryjny:
        def Beep(self, frequency, duration):
            raise RuntimeError("brak karty dźwiękowej")

    monkeypatch.setattr(dzwieki, "winsound", Awaryjny())
    monkeypatch.setattr(dzwieki, "WYCISZ", False)
    dzwieki.poprawny_znak()  # nie może rzucić wyjątkiem
    dzwieki.bledny_znak()
    _time.sleep(0.2)  # wątek próbuje grać i połyka RuntimeError
    # Wątek musi przeżyć awarię: kolejny sygnał nadal dociera.
    rejestr = Rejestr()
    monkeypatch.setattr(dzwieki, "winsound", rejestr)
    dzwieki.poprawny_znak()
    assert _czekaj(rejestr, 1)


import dzwieki as _dzwieki


def _podstaw_beep(monkeypatch, beep):
    class Udawany:
        Beep = staticmethod(beep)

    monkeypatch.setattr(_dzwieki, "winsound", Udawany)
    monkeypatch.setattr(_dzwieki, "WYCISZ", False)
    monkeypatch.setattr(_dzwieki, "dzwieki_wlaczone", lambda: True)


def test_p14_dzwiek_nie_zatrzymuje_pisania(monkeypatch):
    grane = []

    def beep(czestotliwosc, czas_ms):
        grane.append((czestotliwosc, czas_ms))
        _time.sleep(0.1)

    _podstaw_beep(monkeypatch, beep)
    start = _time.perf_counter()
    for _ in range(10):
        _dzwieki.bledny_znak()
    assert _time.perf_counter() - start < 0.08
    _time.sleep(0.6)
    assert 1 <= len(grane) <= 3
    assert all(czas <= 80 for _, czas in grane)


def test_p14_awaria_dzwieku_nie_konczy_watku(monkeypatch):
    proby = []

    def beep(czestotliwosc, czas_ms):
        proby.append(1)
        raise RuntimeError("brak karty")

    _podstaw_beep(monkeypatch, beep)
    _dzwieki.bledny_znak()
    _time.sleep(0.2)
    _dzwieki.bledny_znak()
    _time.sleep(0.2)
    assert len(proby) == 2


def test_ustawienia_dzwiekow_sa_buforowane_i_odswiezane(tmp_path, monkeypatch):
    logika.ustaw_katalog_danych(tmp_path)
    dzwieki._wczytane_ustawienia.cache_clear()
    try:
        logika.zapisz_ustawienia({"dzwieki": True, "dzwieki_kazdy_znak": True})
        odczyty = []
        oryginal = logika.wczytaj_ustawienia

        def odczytaj(sciezka):
            odczyty.append(sciezka)
            return oryginal(sciezka)

        monkeypatch.setattr(logika, "wczytaj_ustawienia", odczytaj)
        for _ in range(20):
            assert dzwieki.kazdy_znak_dzwieki()
            assert dzwieki.dzwieki_wlaczone()
        assert len(odczyty) == 1
        logika.zapisz_ustawienia({"dzwieki": False})
        assert not dzwieki.dzwieki_wlaczone()
        assert len(odczyty) == 2
    finally:
        dzwieki._wczytane_ustawienia.cache_clear()
        logika.ustaw_katalog_danych(None)
