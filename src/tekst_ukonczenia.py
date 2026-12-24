"""Tekst po ukonczeniu zwyklej lekcji (bez planu i bez wlasnego tekstu).

Czysta funkcja wydzielona z okno.ukoncz_lekcje, zeby dalo sie ja testowac
bez okna. Nie zapisuje niczego i nie czyta plikow.
"""
import plan_nauki
import statystyki as zestawienia


def tekst_ukonczenia(celnosc, na_minute, *, wklejono=False, limit_sesji=False,
                     rekord=None, pierwszy=False, najlepsze=None):
    """Zwraca komunikat po lekcji.

    rekord: True gdy zapisano nowy rekord, False gdy nie, None gdy rekord
    w ogole nie byl sprawdzany (tekst wklejony albo tryb na czas).
    najlepsze: (celnosc, tempo) dotychczasowego rekordu, gdy rekord=False.
    """
    tekst = "Lekcja ukończona! Celność {}%, prędkość {}.".format(
        zestawienia.liczba(celnosc), zestawienia.tempo(na_minute))
    if not wklejono and not limit_sesji:
        if celnosc >= plan_nauki.PROG_ZALICZENIA:
            tekst = tekst.replace("ukończona!", "ukończona i zaliczona!")
        else:
            # Monitor brajlowski ma zwykle 40 pól, więc to idzie na początek.
            tekst = "Koniec. Celność {}%, do zaliczenia {}%. Prędkość {}.".format(
                zestawienia.liczba(celnosc), plan_nauki.PROG_ZALICZENIA,
                zestawienia.tempo(na_minute))
    if wklejono:
        tekst += " Tekst był wklejony, więc nie liczy się do rekordu."
    elif limit_sesji:
        pass  # tryb na czas ma dłuższy tekst, więc nie zmienia rekordu
    elif rekord:
        if not pierwszy:
            tekst += " Nowy rekord tej lekcji!"
    elif najlepsze:
        tekst += (" Twój najlepszy wynik tej lekcji: celność {}%, "
                  "prędkość {}.".format(zestawienia.liczba(najlepsze[0]),
                                        zestawienia.tempo(najlepsze[1])))
    return tekst

