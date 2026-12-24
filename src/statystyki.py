"""Zestawienia wyników i "wykres tekstowy" czytelny dla czytnika ekranu.

Czysta logika bez wx. Wejściem jest historia z wyniki.jsonl: lista słowników
z polami data, lekcja, czas_s, znaki, bledy, celnosc, znaki_na_minute
i opcjonalnie bledy_znaki, wklejony, tryb.

Wykres nie używa znaków typu klocki ani gwiazdki: czytnik ekranu albo je
pomija, albo czyta po jednym. Zamiast tego podaje zakres, kierunek zmiany
i po jednym krótkim zdaniu na punkt.

Uwaga przy imporcie obok logika.py, gdzie jest funkcja statystyki():
`import statystyki as zestawienia`.
"""

import json
import math
from datetime import date, datetime, timedelta
from pathlib import Path

import wymowa

_MIESIACE = (
    "stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca",
    "sierpnia", "września", "października", "listopada", "grudnia",
)


# --- polszczyzna -----------------------------------------------------------

def odmien(ile, jeden, kilka, wiele):
    """Forma rzeczownika po liczbie: 1 lekcja, 2 lekcje, 5 lekcji."""
    ile = abs(int(ile))
    if ile == 1:
        return jeden
    if 2 <= ile % 10 <= 4 and not 12 <= ile % 100 <= 14:
        return kilka
    return wiele


def liczba(wartosc):
    """Liczba z przecinkiem i najwyżej jednym miejscem: 95,5 albo 80."""
    tekst = "{:.1f}".format(float(wartosc))
    if tekst.endswith(".0"):
        tekst = tekst[:-2]
    return "0" if tekst == "-0" else tekst.replace(".", ",")


def tempo(wartosc):
    """Prędkość słowami: "1 znak na minutę", "60 znaków na minutę"."""
    wartosc = round(float(wartosc), 1)
    if wartosc == int(wartosc):
        forma = odmien(wartosc, "znak", "znaki", "znaków")
    else:
        forma = "znaku"
    return "{} {} na minutę".format(liczba(wartosc), forma)


def czas_po_polsku(sekundy):
    """Czas słowami: "1 godzina 5 minut", "2 minuty 3 sekundy"."""
    calosc = max(int(round(sekundy)), 0)
    godziny, reszta = divmod(calosc, 3600)
    minuty, sek = divmod(reszta, 60)
    czesci = []
    if godziny:
        czesci.append("{} {}".format(
            godziny, odmien(godziny, "godzina", "godziny", "godzin")))
    if minuty:
        czesci.append("{} {}".format(
            minuty, odmien(minuty, "minuta", "minuty", "minut")))
    if sek and not godziny or not czesci:
        czesci.append("{} {}".format(
            sek, odmien(sek, "sekunda", "sekundy", "sekund")))
    return " ".join(czesci)


def data_po_polsku(kiedy, z_godzina=True):
    """"21 grudnia, 22:04". Brak daty daje "brak daty"."""
    if isinstance(kiedy, str):
        kiedy = _na_date(kiedy)
    if not isinstance(kiedy, date):
        return "brak daty"
    tekst = "{} {}".format(kiedy.day, _MIESIACE[kiedy.month - 1])
    if z_godzina and isinstance(kiedy, datetime):
        tekst += ", {:02d}:{:02d}".format(kiedy.hour, kiedy.minute)
    return tekst


# --- odczyt i sprawdzanie wpisów -------------------------------------------

def _na_date(tekst):
    try:
        return datetime.fromisoformat(tekst)
    except (TypeError, ValueError):
        return None


def _na_liczbe(wartosc, domyslna=None):
    """Skończona liczba nieujemna albo wartość domyślna."""
    if isinstance(wartosc, bool):
        return domyslna
    try:
        wynik = float(wartosc)
    except (TypeError, ValueError, OverflowError):
        return domyslna
    if not math.isfinite(wynik) or wynik < 0:
        return domyslna
    return wynik


def wczytaj(sciezka):
    """Lista słowników z pliku JSON Lines; złe linie i brak pliku pomija."""
    try:
        tresc = Path(sciezka).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    wpisy = []
    for linia in tresc.splitlines():
        try:
            wpis = json.loads(linia)
        except (ValueError, RecursionError):
            continue
        if isinstance(wpis, dict):
            wpisy.append(wpis)
    return wpisy


class _Migawka:
    """Jednorazowo sprawdzona historia na czas tworzenia raportu lub planu.
    
    Bez globalnego cache: każde nowe otwarcie widzi aktualne wyniki.
    """
    def __init__(self, historia):
        self.wpisy = tuple(poprawne_wpisy(historia, z_wklejonymi=True, z_gra=True))

    def wybierz(self, z_wklejonymi, z_gra):
        return [w for w in self.wpisy
                if (z_wklejonymi or not w["wklejony"])
                and (z_gra or w["tryb"] != "klawiatura")]


def migawka(historia):
    return historia if isinstance(historia, _Migawka) else _Migawka(historia)


def poprawne_wpisy(historia, z_wklejonymi=False, z_gra=False):
    """Wpisy z sensownymi liczbami, w jednolitej postaci.

    Pomija śmieci, celność spoza 0-100 i (domyślnie) wklejony tekst oraz grę
    "Znajdź klawisz" (tryb "klawiatura"), która ma inne tempo niż pisanie.
    """
    if isinstance(historia, _Migawka):
        return historia.wybierz(z_wklejonymi, z_gra)
    wynik = []
    for wpis in historia or []:
        if not isinstance(wpis, dict):
            continue
        if wpis.get("wklejony") is True and not z_wklejonymi:
            continue
        if wpis.get("tryb") == "klawiatura" and not z_gra:
            continue
        celnosc = _na_liczbe(wpis.get("celnosc"))
        predkosc = _na_liczbe(wpis.get("znaki_na_minute"))
        if celnosc is None or celnosc > 100 or predkosc is None:
            continue
        bledy_znaki = {}
        surowe = wpis.get("bledy_znaki")
        if isinstance(surowe, dict):
            for znak, ile in surowe.items():
                ile = _na_liczbe(ile, 0)
                if isinstance(znak, str) and len(znak) == 1 and ile >= 1:
                    bledy_znaki[znak] = int(ile)
        lekcja = wpis.get("lekcja")
        tryb = wpis.get("tryb")
        wynik.append({
            "data": _na_date(wpis.get("data")),
            "lekcja": lekcja if isinstance(lekcja, str) else "?",
            "celnosc": celnosc,
            "predkosc": predkosc,
            "czas_s": _na_liczbe(wpis.get("czas_s"), 0.0),
            "znaki": int(_na_liczbe(wpis.get("znaki"), 0)),
            "bledy": int(_na_liczbe(wpis.get("bledy"), 0)),
            "bledy_znaki": bledy_znaki,
            "tryb": tryb if isinstance(tryb, str) else "",
            "wklejony": wpis.get("wklejony") is True,
        })
    return wynik


# --- agregacja -------------------------------------------------------------

def _srednia(wartosci):
    return round(sum(wartosci) / len(wartosci), 1) if wartosci else 0.0


def _zbierz(wpisy):
    return {
        "liczba": len(wpisy),
        "celnosc_srednia": _srednia([w["celnosc"] for w in wpisy]),
        "predkosc_srednia": _srednia([w["predkosc"] for w in wpisy]),
        "celnosc_najlepsza": max((w["celnosc"] for w in wpisy), default=0.0),
        "predkosc_najlepsza": max((w["predkosc"] for w in wpisy), default=0.0),
        "czas_s": round(sum(w["czas_s"] for w in wpisy), 1),
        "znaki": sum(w["znaki"] for w in wpisy),
    }


def podsumowanie(historia):
    """Słownik: liczba, średnie i najlepsze wyniki, łączny czas i znaki."""
    return _zbierz(poprawne_wpisy(historia))


def wedlug_lekcji(historia):
    """Lista zestawień dla lekcji, w kolejności pierwszego ćwiczenia."""
    grupy = {}
    for wpis in poprawne_wpisy(historia):
        grupy.setdefault(wpis["lekcja"], []).append(wpis)
    return [dict(_zbierz(wpisy), lekcja=nazwa, ostatnia=wpisy[-1])
            for nazwa, wpisy in grupy.items()]


def wedlug_dni(historia):
    """Lista zestawień dziennych, najstarszy dzień pierwszy."""
    grupy = {}
    for wpis in poprawne_wpisy(historia):
        if wpis["data"]:
            grupy.setdefault(wpis["data"].date(), []).append(wpis)
    return [dict(_zbierz(grupy[dzien]), dzien=dzien) for dzien in sorted(grupy)]


def dni_z_rzedu(historia, dzisiaj=None):
    """Ile dni z rzędu z ćwiczeniami, licząc od dziś albo od wczoraj."""
    dzisiaj = dzisiaj or date.today()
    dni = {w["data"].date()
           for w in poprawne_wpisy(historia, z_gra=True) if w["data"]}
    dzien = dzisiaj if dzisiaj in dni else dzisiaj - timedelta(days=1)
    ile = 0
    while dzien in dni:
        ile += 1
        dzien -= timedelta(days=1)
    return ile


def trudne_znaki(historia, n=5, ostatnie=None):
    """Pary (znak, liczba błędów), od najczęstszego.

    ostatnie ogranicza zliczanie do tylu ostatnich sesji.
    """
    wpisy = poprawne_wpisy(historia, z_gra=True)
    if ostatnie:
        wpisy = wpisy[-ostatnie:]
    suma = {}
    for wpis in wpisy:
        for znak, ile in wpis["bledy_znaki"].items():
            suma[znak] = suma.get(znak, 0) + ile
    return sorted(suma.items(), key=lambda p: (-p[1], p[0]))[:max(n, 0)]


# --- teksty ----------------------------------------------------------------

def _z_jednostka(wartosc, jednostka):
    if not jednostka:
        return liczba(wartosc)
    if jednostka == "%":
        return liczba(wartosc) + "%"
    return "{} {}".format(liczba(wartosc), jednostka)


def wykres_tekstowy(punkty, tytul, jednostka=""):
    """Opis przebiegu wartości zamiast rysunku.

    punkty: lista par (etykieta, liczba), najstarszy pierwszy.
    Pierwsza linia to tytuł, druga streszczenie, dalej po linii na punkt.
    """
    punkty = [(str(e), float(w)) for e, w in punkty]
    if not punkty:
        return "{}: brak danych.".format(tytul)
    wartosci = [w for _, w in punkty]
    ile = len(punkty)
    linie = ["{}, {} {}.".format(tytul, ile,
                                 odmien(ile, "wynik", "wyniki", "wyników"))]
    if ile > 1:
        zmiana = round(wartosci[-1] - wartosci[0], 1)
        if zmiana > 0:
            kierunek = "wzrost o " + liczba(zmiana)
        elif zmiana < 0:
            kierunek = "spadek o " + liczba(-zmiana)
        else:
            kierunek = "bez zmiany"
        linie.append("Najniżej {}, najwyżej {}. Od pierwszego do ostatniego: {}."
                     .format(_z_jednostka(min(wartosci), jednostka),
                             _z_jednostka(max(wartosci), jednostka), kierunek))
    poprzednia = None
    for numer, (etykieta, wartosc) in enumerate(punkty, 1):
        linia = "{} z {}, {}: {}".format(
            numer, ile, etykieta, _z_jednostka(wartosc, jednostka))
        if poprzednia is not None:
            roznica = round(wartosc - poprzednia, 1)
            if roznica > 0:
                linia += ", o {} więcej".format(liczba(roznica))
            elif roznica < 0:
                linia += ", o {} mniej".format(liczba(-roznica))
            else:
                linia += ", tyle samo"
        linie.append(linia + ".")
        poprzednia = wartosc
    return "\n".join(linie)


def opis_trudnych_znakow(pary):
    """"spacja (4 błędy), z z kropką (1 błąd)" albo informacja o braku."""
    if not pary:
        return "Brak danych o trudnych znakach."
    czesci = ["{} ({} {})".format(wymowa.nazwa_znaku(znak), ile,
                                  odmien(ile, "błąd", "błędy", "błędów"))
              for znak, ile in pary]
    return "Najtrudniejsze znaki: {}.".format(", ".join(czesci))


# Tyle najtrudniejszych znaków mieści się w krótkim komunikacie.
TRUDNE_W_SKROCIE = 3


def opis_podsumowania(historia, dzisiaj=None):
    """Krótkie streszczenie, jedna informacja w linii."""
    historia = migawka(historia)
    dane = podsumowanie(historia)
    wszystkie = poprawne_wpisy(historia, z_gra=True)
    if not wszystkie:
        return "Brak zapisanych wyników. Ukończ lekcję, a pojawią się tutaj."
    dzien = dzisiaj or date.today()
    czasy = [w["czas_s"] for w in wszystkie
             if w["data"] and w["data"].date() == dzien]
    linia_dzis = ("Czas ćwiczeń dzisiaj: {}.".format(czas_po_polsku(sum(czasy)))
                  if czasy else "Dzisiaj: jeszcze bez ćwiczeń.")
    linia_serii = "Dni z rzędu: {}.".format(dni_z_rzedu(historia, dzisiaj))
    if not dane["liczba"]:
        # Sama gra: nie ma czego uśredniać, ale ćwiczenie się liczy.
        return "\n".join(
            ["Nie ma jeszcze wyników lekcji.", linia_dzis, linia_serii])
    # Czytane na głos: najpierw to, co dotyczy dzisiaj, sumy na końcu.
    return "\n".join([
        linia_dzis,
        linia_serii,
        "Średnia celność {}%, średnia prędkość {}.".format(
            liczba(dane["celnosc_srednia"]), tempo(dane["predkosc_srednia"])),
        "Najlepsza celność {}%, prędkość {}.".format(
            liczba(dane["celnosc_najlepsza"]),
            tempo(dane["predkosc_najlepsza"])),
        "Liczba sesji: {}.".format(dane["liczba"]),
        "Razem: {}.".format(czas_po_polsku(dane["czas_s"])),
        opis_trudnych_znakow(trudne_znaki(historia)[:TRUDNE_W_SKROCIE]),
    ])


def opis_lekcji(historia, nazwa):
    """Wyniki jednej lekcji w jednym akapicie."""
    for zestaw in wedlug_lekcji(historia):
        if zestaw["lekcja"] == nazwa:
            return opis_zestawu(zestaw)
    return "Lekcja {}: brak wyników.".format(nazwa)


def opis_zestawu(zestaw):
    """Akapit o lekcji z gotowego wpisu z wedlug_lekcji()."""
    ostatnia = zestaw["ostatnia"]
    return ("Lekcja {}: {} {}. Ostatnio celność {}%, {}. "
            "Najlepsza celność {}%, najlepsza prędkość {}.".format(
                zestaw["lekcja"], zestaw["liczba"],
                odmien(zestaw["liczba"], "podejście", "podejścia",
                       "podejść"),
                liczba(ostatnia["celnosc"]), tempo(ostatnia["predkosc"]),
                liczba(zestaw["celnosc_najlepsza"]),
                tempo(zestaw["predkosc_najlepsza"])))


_JEDNOSTKI_ZMIANY = {
    "celnosc": (("punkt", "punkty", "punktów"), "", "lepiej", "słabiej"),
    "predkosc": (("znak", "znaki", "znaków"), " na minutę",
                 "szybciej", "wolniej"),
}


def _zmiana(teraz, wczesniej, klucz):
    """Słowami, o ile zmieniła się celność albo prędkość przez tydzień."""
    roznica = round(teraz - wczesniej)
    if not roznica:
        return "tyle samo co tydzień wcześniej"
    formy, dopisek, wiecej, mniej = _JEDNOSTKI_ZMIANY[klucz]
    ile = abs(roznica)
    return "o {} {}{} {} niż tydzień wcześniej".format(
        ile, odmien(ile, *formy), dopisek, wiecej if roznica > 0 else mniej)


def opis_tygodnia(historia, dzisiaj=None):
    """Ostatnie 7 dni w porównaniu z poprzednimi 7. None, gdy nic tam nie ma."""
    dzisiaj = dzisiaj or date.today()
    teraz, wczesniej = [], []
    for wpis in poprawne_wpisy(historia, z_gra=True):
        if wpis["data"]:
            temu = (dzisiaj - wpis["data"].date()).days
            if 0 <= temu < 14:
                (teraz if temu < 7 else wczesniej).append(wpis)
    if not teraz and not wczesniej:
        return None
    czas = lambda wpisy: czas_po_polsku(sum(w["czas_s"] for w in wpisy))
    dni = lambda wpisy: len({w["data"].date() for w in wpisy})
    if not teraz:
        return ("W ostatnich 7 dniach bez ćwiczeń. Tydzień wcześniej: {}."
                .format(czas(wczesniej)))
    linie = ["Czas ćwiczeń: {}.".format(czas(teraz)),
             "Dni z ćwiczeniami: {} z 7.".format(dni(teraz))]
    if wczesniej:
        linie[0] = "Czas ćwiczeń: {}, tydzień wcześniej {}.".format(
            czas(teraz), czas(wczesniej))
        linie[1] = "Dni z ćwiczeniami: {} z 7, tydzień wcześniej {}.".format(
            dni(teraz), dni(wczesniej))
    # Średnie tylko z pisania: gra ma inne tempo.
    nowe = [w for w in teraz if w["tryb"] != "klawiatura"]
    stare = [w for w in wczesniej if w["tryb"] != "klawiatura"]
    if nowe:
        for klucz, tytul, zapis in (
                ("celnosc", "Średnia celność",
                 lambda v: liczba(v) + "%"),
                ("predkosc", "Średnia prędkość", tempo)):
            srednia = _srednia([w[klucz] for w in nowe])
            linia = "{}: {}".format(tytul, zapis(srednia))
            if stare:
                linia += ", " + _zmiana(
                    srednia, _srednia([w[klucz] for w in stare]), klucz)
            linie.append(linia + ".")
    return "\n".join(linie)


def sekcje_raportu(historia, dzisiaj=None, ostatnie=10):
    """Raport w częściach: lista par (tytuł, tekst).

    Krótkie części da się czytać po jednej, zamiast jednego długiego
    komunikatu.
    """
    historia = migawka(historia)
    sekcje = [("Podsumowanie", opis_podsumowania(historia, dzisiaj))]
    wpisy = poprawne_wpisy(historia)[-ostatnie:] if ostatnie > 0 else []
    if not wpisy:
        return sekcje
    etykiety = [data_po_polsku(w["data"]) for w in wpisy]
    sekcje.append(("Celność", wykres_tekstowy(
        list(zip(etykiety, [w["celnosc"] for w in wpisy])), "Celność", "%")))
    sekcje.append(("Prędkość", wykres_tekstowy(
        list(zip(etykiety, [w["predkosc"] for w in wpisy])),
        "Prędkość w znakach na minutę")))
    dni = wedlug_dni(historia)[-7:]
    if dni:
        sekcje.append(("Dni", wykres_tekstowy(
            [(data_po_polsku(z["dzien"]), z["czas_s"] / 60) for z in dni],
            "Czas ćwiczeń w minutach")))
    return sekcje
