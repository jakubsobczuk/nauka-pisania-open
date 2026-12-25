"""Logika nauki pisania: porównywanie, statystyki, zapis postępów.

Modul bez interfejsu, żeby dało się go testować pytestem.
"""

import os

import json
import math
import miejsce_danych
import odczyt
import sys
import ustawienia as ust
import wymowa
from datetime import datetime
from pathlib import Path
from statystyki import odmien  # noqa: F401 (używa jej okno)

NAZWA_PLIKU_POSTEPOW = "postepy.jsonl"
NAZWA_PLIKU_USTAWIEN = "ustawienia.json"
NAZWA_PLIKU_WYNIKOW = "wyniki.json"
NAZWA_PLIKU_HISTORII = "wyniki.jsonl"
DOMYSLNE_USTAWIENIA = ust.domyslne()

_katalog_danych = None


def ustaw_katalog_danych(katalog):
    """Ustawia katalog zapisu danych (np. katalog tymczasowy w testach).

    None przywraca zapis domyślny: obok skryptu, a w exe obok pliku exe.
    """
    global _katalog_danych
    _katalog_danych = Path(katalog) if katalog else None


def _katalog_baza():
    """Bieżący katalog zapisu danych."""
    if _katalog_danych is not None:
        return _katalog_danych
    if getattr(sys, "frozen", False):
        return miejsce_danych.katalog_programu()
    return Path(__file__).resolve().parent


def sciezka_wynikow():
    """Plik najlepszych wyników w katalogu danych."""
    return _katalog_baza() / NAZWA_PLIKU_WYNIKOW


def sciezka_postepow():
    """Plik zapisu postępów w katalogu danych."""
    return _katalog_baza() / NAZWA_PLIKU_POSTEPOW


def sciezka_ustawien():
    """Plik ustawień w katalogu danych."""
    return _katalog_baza() / NAZWA_PLIKU_USTAWIEN


def wczytaj_ustawienia(sciezka=None):
    """Słownik ustawień; brak pliku albo zła wartość daje domyślne."""
    return ust.wczytaj(sciezka or sciezka_ustawien())[0]


def zapisz_ustawienia(ustawienia, sciezka=None):
    """Zapisuje ustawienia. Zwraca True albo False, nie rzuca wyjątku."""
    return ust.zapisz(ustawienia, sciezka or sciezka_ustawien())


def porownaj(wprowadzone, wzorcowe, ignoruj_wielkosc=False):
    """Porównuje wpisany tekst ze wzorcem.

    Zwraca krotkę (liczba_poprawnych, liczba_bledow). Błędem jest każda
    zła pozycja oraz każdy dodatkowy znak ponad wzorzec.
    """
    if ignoruj_wielkosc:
        wprowadzone = wprowadzone.casefold()
        wzorcowe = wzorcowe.casefold()
    poprawne = 0
    for i, znak in enumerate(wprowadzone):
        if i < len(wzorcowe) and znak == wzorcowe[i]:
            poprawne += 1
    bledy = len(wprowadzone) - poprawne
    return poprawne, bledy


def pierwszy_blad(wprowadzone, wzorcowe, ignoruj_wielkosc=False):
    """Indeks pierwszego niedopasowania albo -1 gdy wszystko się zgadza.

    Zwraca też długość wzorca, żeby wywołaujący mógł odróżnić „za mało
    wpisanego” od „wszystko dobrze”.
    """
    if ignoruj_wielkosc:
        wprowadzone = wprowadzone.casefold()
        wzorcowe = wzorcowe.casefold()
    for i, znak in enumerate(wprowadzone):
        if i >= len(wzorcowe) or znak != wzorcowe[i]:
            return i
    if len(wprowadzone) > len(wzorcowe):
        return len(wzorcowe)
    return -1


def nowe_bledy(poprzedni, biezacy, wzorcowe, ignoruj_wielkosc=False):
    """Błędy właśnie dopisane do tekstu: słownik {oczekiwany znak: 1}.

    Odrzuca wspólny początek i wspólny koniec obu tekstów; liczy tylko
    pozycje dodanego fragmentu, przed którymi cały tekst jest zgodny
    ze wzorcem (jeden błąd nie ciągnie za sobą następnych). Znaki ponad
    wzorzec i usuwanie dają {}.
    """
    if ignoruj_wielkosc:
        poprzedni = poprzedni.casefold()
        biezacy = biezacy.casefold()
        wzorcowe = wzorcowe.casefold()
    poczatek = 0
    while (
        poczatek < len(poprzedni)
        and poczatek < len(biezacy)
        and poprzedni[poczatek] == biezacy[poczatek]
    ):
        poczatek += 1
    koniec = 0
    while (
        koniec < len(poprzedni) - poczatek
        and koniec < len(biezacy) - poczatek
        and poprzedni[len(poprzedni) - 1 - koniec]
        == biezacy[len(biezacy) - 1 - koniec]
    ):
        koniec += 1
    fragment = biezacy[poczatek : len(biezacy) - koniec]
    wyniki = {}
    for i, znak in enumerate(fragment):
        pozycja = poczatek + i
        if pozycja < len(wzorcowe) and biezacy[:pozycja] == wzorcowe[:pozycja]:
            if znak != wzorcowe[pozycja]:
                wyniki[wzorcowe[pozycja]] = 1
    return wyniki


def ile_dodano(poprzedni, biezacy):
    """O ile znaków tekst urósł między dwoma zmianami (wykrywanie wklejenia).

    Duży jednorazowy przyrost (powyżej progu w oknie) oznacza wklejenie,
    a nie pisanie klawiaturą. Ujemny wynik (tekst skrócony) też jest OK:
    porównanie z progiem zwróci wtedy fałsz.
    """
    return len(biezacy) - len(poprzedni)


def statystyki(czas_s, znaki, bledy):
    """Zwraca krotkę (celność w %, znaki na minutę), zaokrąglone do 0,1."""
    if czas_s <= 0 or znaki <= 0:
        return 0.0, 0.0
    celnosc = 100.0 * max(znaki - bledy, 0) / znaki
    na_minute = znaki / czas_s * 60.0
    return round(celnosc, 1), round(na_minute, 1)


def _liczba(wartosc):
    """Formatuje liczbę bez zbędnych zer dziesiętnych (95.0 -> '95')."""
    if wartosc == int(wartosc):
        return str(int(wartosc))
    return str(wartosc)


def _na_liczba(wartosc):
    """Zamienia na float; śmieci, NaN i nieskończoność dają 0.0."""
    try:
        liczba = float(wartosc)
    except (TypeError, ValueError, OverflowError):
        return 0.0
    return liczba if math.isfinite(liczba) else 0.0


def opis_sesji(czas_s, znaki, bledy):
    """Zwraca czytelne zdanie po polsku: celność, prędkość i czas.

    Wykorzystuje statystyki(czas_s, znaki, bledy), więc dla czas_s <= 0
    lub znaki <= 0 zwraca zera zamiast dzielić przez zero.
    """
    celnosc, na_minute = statystyki(czas_s, znaki, bledy)
    return "Celność: {}%, prędkość: {} znak/min (czas: {} s).".format(
        _liczba(celnosc), _liczba(na_minute), _liczba(czas_s))


def opis_trudnych_znakow(najtrudniejsze):
    """Opis listy (znak, liczba) z najtrudniejszych znaków do komunikatu.

    Pusta lista daje komunikat 'Brak danych o trudnych znakach.'.
    """
    if not najtrudniejsze:
        return "Brak danych o trudnych znakach."
    czesci = ["{}: {} {}".format(wymowa.nazwa_znaku(znak), liczba,
                                 odmien(liczba, "błąd", "błędy", "błędów"))
              for znak, liczba in najtrudniejsze]
    return "Najtrudniejsze znaki: {}.".format(", ".join(czesci))


def komunikat_bledu(pozycja, oczekiwano, wpisano):
    """Komunikat błędu: pozycja (1-based), oczekiwany i wpisany znak."""
    # Sama spacja w cudzysłowie byłaby dla czytnika ekranu ciszą.
    oczekiwano, wpisano = ("spacja" if z == " " else z
                           for z in (oczekiwano, wpisano))
    return "Błąd na pozycji {}: ma być '{}', jest '{}'.".format(
        pozycja + 1, oczekiwano, wpisano)


def _czytaj_wyniki(sciezka):
    """Rekordy z pliku. OSError: plik jest, ale nie da się go teraz odczytać."""
    try:
        dane = json.loads(odczyt.tekst(sciezka))
    except (FileNotFoundError, ValueError, RecursionError):
        return {}
    if not isinstance(dane, dict):
        return {}
    return {n: tuple(w) for n, w in dane.items() if _poprawny_rekord(w)}


def wczytaj_wyniki(sciezka=None):
    """Słownik rekordów: nazwa lekcji -> (celność, prędkość).

    Brak pliku daje pusty słownik, zły rekord jest pomijany.
    """
    try:
        return _czytaj_wyniki(Path(sciezka) if sciezka else sciezka_wynikow())
    except OSError:
        return {}


def zapisz_najlepszy_wynik(nazwa_lekcji, celnosc, na_minute, sciezka=None):
    """Zapisuje wynik lekcji, jeśli jest lepszy od zapisanego dotąd.

    Lepszy znaczy wyższa celność; przy równej celności - wyższa prędkość.
    Wynik 0% celności i 0 znak/min (np. po wklejeniu całego tekstu) nie jest
    nigdy zapisywany jako rekord. Zwraca True gdy zapisano nowy rekord,
    False w przeciwnym razie, także gdy pliku nie da się teraz odczytać.
    """
    if celnosc <= 0.0 and na_minute <= 0.0:
        return False
    sciezka = Path(sciezka) if sciezka else sciezka_wynikow()
    try:
        wyniki = _czytaj_wyniki(sciezka)
    except OSError:
        return False  # zapis skasowałby rekordy, których teraz nie widać
    poprzedni = wyniki.get(nazwa_lekcji)
    if poprzedni is not None and (celnosc, na_minute) <= poprzedni:
        return False
    wyniki[nazwa_lekcji] = (celnosc, na_minute)
    return _zapisz_calosc(sciezka, json.dumps(wyniki, ensure_ascii=False))


def dodaj_postep(wpis, sciezka=None):
    """Dopisuje sesję do postępów. Zwraca True albo False."""
    return _dopisz_jsonl(Path(sciezka) if sciezka else sciezka_postepow(), wpis)


def _czytaj_jsonl(sciezka):
    """Lista słowników z pliku JSON Lines; złe linie są pomijane."""
    try:
        tresc = odczyt.tekst(sciezka, bledy="replace")
    except OSError:
        return []
    wpisy = []
    for linia in tresc.split("\n"):
        try:
            wpis = json.loads(linia)
        except (ValueError, RecursionError):
            continue
        if isinstance(wpis, dict):
            wpisy.append(wpis)
    return wpisy


def wczytaj_postepy(sciezka=None):
    """Zwraca listę wpisów postępów; brak pliku daje pustą listę."""
    return _czytaj_jsonl(sciezka or sciezka_postepow())


def sciezka_historii():
    """Plik historii wyników (JSON Lines) w katalogu danych."""
    return _katalog_baza() / NAZWA_PLIKU_HISTORII


def dodaj_rekord_historii(wpis, sciezka=None):
    """Dopisuje sesję do historii wyniki.jsonl. Zwraca True albo False."""
    return _dopisz_jsonl(Path(sciezka) if sciezka else sciezka_historii(), wpis)


def wczytaj_historie(sciezka=None):
    """Zwraca listę rekordów historii; brak pliku daje pustą listę.

    Uszkodzone linie JSON Lines są pomijane (patrz _czytaj_jsonl).
    """
    return _czytaj_jsonl(sciezka or sciezka_historii())


def zapisz_wynik_sesji(wpis):
    """Zapisuje sesję do postępów i do historii. True, gdy oba się udały."""
    postep = dodaj_postep(wpis)
    return dodaj_rekord_historii(wpis) and postep


def statystyki_historii(historia, ostatnie_n=10):
    """Zbiera historię wyników w dane dla okna Statystyki.

    Zwraca słownik z polami:
      "liczba_sesji" - liczba poprawnych wpisów w historii,
      "sesje" - ostatnie ostatnie_n wpisów (najstarszy pierwszy),
      "celnosc_srednia", "predkosc_srednia" - średnie ze wszystkich wpisów,
      "trend" - "brak danych" przy mniej niż 2 sesjach, inaczej "rosnie",
        "maleje" albo "stabilny": porównanie średniej celności ostatnich
        min(5, len//2) sesji ze średnią poprzednich; różnica ponad 2 punkty
        procentowe w którą stronę decyduje o kierunku,
      "trend_roznica" - różnica tych średnich (ostatnie minus poprzednie),
      "trudne_znaki" - co najwyżej 5 par (znak, liczba_bledow), błędy
        per znak sumowane po całej historii (pole "bledy_znaki" wpisów).
    Pusta historia (lub sama śmieci) daje zera i "brak danych".
    """
    wpisy = [w for w in historia
             if isinstance(w, dict) and not w.get("wklejony")]
    if not wpisy:
        return {"liczba_sesji": 0, "sesje": [], "celnosc_srednia": 0.0,
                "predkosc_srednia": 0.0, "trend": "brak danych",
                "trend_roznica": 0.0, "trudne_znaki": []}
    celności = [_na_liczba(w.get("celnosc")) for w in wpisy]
    predkosci = [_na_liczba(w.get("znaki_na_minute"))
                  for w in wpisy]
    celnosc_srednia = round(sum(celności) / len(celności), 1)
    predkosc_srednia = round(sum(predkosci) / len(predkosci), 1)
    if len(wpisy) < 2:
        trend, roznica = "brak danych", 0.0
    else:
        n = min(5, len(wpisy) // 2)
        ostatnie = celności[-n:]
        poprzednie = celności[:-n]
        if poprzednie:
            roznica = round(sum(ostatnie) / len(ostatnie)
                            - sum(poprzednie) / len(poprzednie), 1)
        else:
            roznica = 0.0
        if roznica > 2.0:
            trend = "rosnie"
        elif roznica < -2.0:
            trend = "maleje"
        else:
            trend = "stabilny"
    zbiorcze = {}
    for w in wpisy:
        bledy = w.get("bledy_znaki")
        if isinstance(bledy, dict):
            for znak, liczba in bledy.items():
                zbiorcze[znak] = zbiorcze.get(znak, 0) + int(_na_liczba(liczba))
    trudne = najtrudniejsze_znaki(zbiorcze, n=5)
    sesje = wpisy[-ostatnie_n:] if ostatnie_n > 0 else wpisy
    return {"liczba_sesji": len(wpisy), "sesje": sesje,
            "celnosc_srednia": celnosc_srednia,
            "predkosc_srednia": predkosc_srednia,
            "trend": trend, "trend_roznica": roznica,
            "trudne_znaki": trudne}


def opis_statystyk_dla_okna(stat):
    """Składa wieloliniowy tekst raportu do pola tylko do odczytu.

    Jedna informacja na linię, żeby NVDA czytał ją osobno; kolejność pól
    odpowiada statystyki_historii.
    """
    if stat["liczba_sesji"] == 0:
        return ("Brak zapisanych wyników. Ukończ lekcję albo tryb na czas, "
                "a wyniki pojawią się tutaj.")
    linie = []
    linie.append("Liczba sesji: {}.".format(stat["liczba_sesji"]))
    linie.append("Średnia celność: {}%, średnia prędkość: {} znak/min."
                 .format(_liczba(stat["celnosc_srednia"]),
                         _liczba(stat["predkosc_srednia"])))
    if stat["trend"] == "brak danych":
        linie.append("Trend: za mało danych (potrzeba co najmniej 2 sesji).")
    else:
        linie.append("Trend celności: {} (różnica {} pkt. proc.).".format(
            stat["trend"], _liczba(stat["trend_roznica"])))
    linie.append(opis_trudnych_znakow(stat["trudne_znaki"]))
    linie.append("Ostatnie sesje (najstarsza pierwsza):")
    for w in stat["sesje"]:
        linie.append("  {} - {}: celność {}%, {} znak/min."
                     .format(w.get("data", "?"), w.get("lekcja", "?"),
                             _liczba(_na_liczba(w.get("celnosc"))),
                             _liczba(_na_liczba(w.get("znaki_na_minute")))))
    return "\n".join(linie)


def podsumowanie_postepow(wpisy):
    """Średnia celność i średnia prędkość ze wszystkich wpisów."""
    wpisy = [w for w in wpisy
             if isinstance(w, dict) and w.get("wklejony") is not True]
    if not wpisy:
        return 0.0, 0.0
    celne = [_na_liczba(w.get("celnosc")) for w in wpisy]
    szybkie = [_na_liczba(w.get("znaki_na_minute")) for w in wpisy]
    return (round(sum(celne) / len(celne), 1),
            round(sum(szybkie) / len(szybkie), 1))


def opis_najlepszych_wynikow(wyniki):
    """Tekst z najlepszym wynikiem każdej lekcji; pusty słownik -> ''."""
    if not wyniki:
        return ""
    czesci = []
    for nazwa, (celnosc, na_minute) in wyniki.items():
        czesci.append("{}: {:.1f}% celności, {:.1f} znak/min".format(
            nazwa, celnosc, na_minute))
    return "; ".join(czesci)


def bledy_na_znak(wprowadzone, wzorcowe, ignoruj_wielkosc=False):
    """Zwraca słownik {znak: liczba_bledow} — statystyka błędów na znak.

    Porównanie pozycyjne: dla każdej pozycji i, gdzie i < len(wzorcowe)
    i wprowadzone[i] != wzorcowe[i], liczba 1 na konto oczekiwanego znaku
    wzorcowe[i]. Znaki wprowadzone ponad długość wzorca są ignorowane
    (liczy je już logika.porownaj). Przy ignoruj_wielkosc=True porównanie
    po casefold; kluczami słownika są znaki wzorca (po casefold).
    """
    if ignoruj_wielkosc:
        wprowadzone = wprowadzone.casefold()
        wzorcowe = wzorcowe.casefold()
    bledy = {}
    for i, oczekiwany in enumerate(wzorcowe):
        if i >= len(wprowadzone):
            break
        if wprowadzone[i] != oczekiwany:
            bledy[oczekiwany] = bledy.get(oczekiwany, 0) + 1
    return bledy


def najtrudniejsze_znaki(bledy, n=5):
    """Zwraca listę krotek (znak, liczba_bledow) — najtrudniejsze znaki.

    Sortowanie: malejąco wg liczby błędów, przy remisie rosnąco wg znaku
    (deterministyczna kolejność). Pomija wpisy z liczbą <= 0.
    Pusty słownik -> []. n <= 0 -> []. Zwraca co najwyżej n pozycji.
    """
    if n <= 0 or not bledy:
        return []
    pozycje = [(znak, liczba) for znak, liczba in bledy.items()
               if liczba > 0]
    pozycje.sort(key=lambda p: (-p[1], p[0]))
    return pozycje[:n]


def nastepne_slowo(wpisane, wzorzec, ignoruj_wielkosc=False):
    """Fragment wzorca do najbliższej spacji: od pierwszego błędu albo
    od końca wpisanego tekstu. Po całym wzorcu zwraca ""."""
    start = pierwszy_blad(wpisane, wzorzec, ignoruj_wielkosc)
    if start < 0:
        start = len(wpisane)
    reszta = wzorzec[start:]
    koniec = reszta.find(" ", 1)
    return reszta if koniec < 0 else reszta[:koniec]


def _poprawny_rekord(wynik):
    """Rekord to dokładnie dwie skończone liczby."""
    return (isinstance(wynik, (list, tuple)) and len(wynik) == 2
            and all(type(x) in (int, float) and math.isfinite(x) for x in wynik))


def zapis_atomicski(sciezka, tresc, kodowanie="utf-8"):
    """Zapis atomowy: .tmp, flush, fsync, replace. Zwraca True albo False.

    fsync gwarantuje, że treść jest na dysku zanim replace podmieni plik,
    więc TerminateProcess i utrata zasilania nie zostawiają pustego ani
    niedokończonego pliku głównego. `kodowanie` pozwala zapisać z BOM
    (np. "utf-8-sig" dla plików CSV otwieranych w Excelu).
    """
    return zapis_atomicski_bytes(Path(sciezka), tresc.encode(kodowanie))


def fsync_sciezki(sciezka):
    """Zrzuca zawartość już zapisanego pliku na dysk (Z4).

    Wołać przed podmianą (os.replace), żeby TerminateProcess i utrata
    zasilania nie zostawiły pliku głównego bez danych.

    Zwraca True, gdy fsync się powiódł, False przy OSError (np. pełny
    dysk). Przy False wołający nadal powinien zrobić os.replace (dane są
    w pamięci systemu) i zalogować ostrzeżenie (H1).
    """
    try:
        with open(sciezka, "r+b") as f:
            f.flush()
            os.fsync(f.fileno())
        return True
    except OSError:
        return False


def zapis_atomicski_bytes(sciezka, dane):
    """Zapis atomowy pliku bajtowego: .tmp, flush, fsync, replace."""
    sciezka = Path(sciezka)
    tymczasowy = sciezka.with_name(sciezka.name + ".tmp")
    try:
        sciezka.parent.mkdir(parents=True, exist_ok=True)
        with open(tymczasowy, "wb") as f:
            f.write(dane)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tymczasowy, sciezka)
        return True
    except OSError:
        try:
            tymczasowy.unlink()
        except OSError:
            pass
        return False


def _zapisz_calosc(sciezka, tresc):
    """Zapis przez plik .tmp, żeby awaria nie zostawiła połowy pliku."""
    return zapis_atomicski(sciezka, tresc)


def _dopisz_jsonl(sciezka, wpis):
    """Dopisuje wpis z datą do pliku JSON Lines. Zwraca True albo False."""
    wpis = {"data": datetime.now().isoformat(timespec="seconds"), **wpis}
    linia = json.dumps(wpis, ensure_ascii=False).encode("utf-8") + b"\n"
    try:
        sciezka.parent.mkdir(parents=True, exist_ok=True)
        with sciezka.open("ab+") as plik:
            if plik.seek(0, os.SEEK_END):
                plik.seek(-1, os.SEEK_END)
                if plik.read(1) != b"\n":
                    # Urwana linia nie może połknąć nowego wyniku.
                    linia = b"\n" + linia
            plik.write(linia)
            plik.flush()
            os.fsync(plik.fileno())
        return True
    except OSError:
        return False


def komunikat_bledu_mowiony(pozycja, oczekiwano, wpisano):
    """Błąd do usłyszenia: najpierw znak, na końcu pozycja."""
    return "Ma być {}, jest {}. Pozycja {}.".format(
        wymowa.nazwa_znaku(oczekiwano), wymowa.nazwa_znaku(wpisano), pozycja + 1)


def tekst_na_czas(tekst, limit_s, znaki_na_minute=600):
    """Powtarza tekst, aż starczy na cały czas nawet bardzo szybkiej osobie."""
    if not tekst:
        return ""
    potrzeba = limit_s / 60 * znaki_na_minute
    ile = max(1, math.ceil((potrzeba + 1) / (len(tekst) + 1)))
    return " ".join([tekst] * ile)
