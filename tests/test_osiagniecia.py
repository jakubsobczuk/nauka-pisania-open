"""Testy osiągnięć."""

import osiagniecia
import raport_okno


def wpis(dzien=1, **inne):
    return dict({"data": "2026-12-{:02}T10:00:00".format(dzien),
                 "lekcja": "A", "celnosc": 100, "znaki_na_minute": 60,
                 "znaki": 40, "bledy": 0, "czas_s": 60}, **inne)


def test_bez_historii_same_cele():
    zdobyte, cele = osiagniecia.zdobyte_i_cele([])
    assert zdobyte == []
    assert len(cele) == 5
    assert cele[0] == "1 ukończone ćwiczenie (masz 0)"
    assert osiagniecia.opis([]).startswith("Jeszcze nic")


def test_pierwsze_cwiczenie():
    zdobyte, cele = osiagniecia.zdobyte_i_cele([wpis()])
    assert zdobyte == ["1 ukończone ćwiczenie", "1 ćwiczenie bez błędu",
                       "Tempo 50 znaków na minutę"]
    assert "10 ukończonych ćwiczeń (masz 1)" in cele
    assert "Tempo 100 znaków na minutę (Twój najlepszy wynik: 60)" in cele


def test_tempo_liczy_sie_tylko_przy_dobrej_celnosci():
    zdobyte, _ = osiagniecia.zdobyte_i_cele(
        [wpis(celnosc=80, znaki_na_minute=220, bledy=8)])
    assert not any(z.startswith("Tempo") for z in zdobyte)


def test_krotkie_albo_z_bledem_nie_jest_bez_bledu():
    zdobyte, _ = osiagniecia.zdobyte_i_cele(
        [wpis(znaki=5), wpis(bledy=2)])
    assert not any("bez błędu" in z for z in zdobyte)


def test_najdluzsza_seria_zostaje_po_przerwie():
    historia = [wpis(d) for d in (1, 2, 3, 3, 10, 12)]
    assert osiagniecia.najdluzsza_seria(historia) == 3
    assert "3 dni z rzędu" in osiagniecia.zdobyte_i_cele(historia)[0]


def test_wysoki_prog_zastepuje_nizsze():
    zdobyte, cele = osiagniecia.zdobyte_i_cele(
        [wpis(czas_s=6 * 3600, znaki_na_minute=350)])
    assert "5 godzin ćwiczeń" in zdobyte
    assert "1 godzina ćwiczeń" not in zdobyte
    assert not any(c.startswith("Tempo") for c in cele)


def test_smieci_i_wklejone_nie_licza_sie():
    historia = [None, {"celnosc": "x"}, wpis(wklejony=True)]
    assert osiagniecia.zdobyte_i_cele(historia)[0] == []


def test_raport_ma_dzial_osiagniec_tylko_z_historia():
    assert "Osiągnięcia" in raport_okno.tekst_raportu([wpis()])
    assert "Osiągnięcia" not in raport_okno.tekst_raportu([])


def test_kilka_znakow_w_trybie_na_czas_to_nie_tempo():
    historia = [wpis(znaki=1, znaki_na_minute=600)]
    zdobyte, _ = osiagniecia.zdobyte_i_cele(historia)
    assert not any("Tempo" in linia for linia in zdobyte)
