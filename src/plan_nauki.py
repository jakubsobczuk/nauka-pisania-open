"""Co ćwiczyć dalej: plan na dziś ułożony z historii wyników.

Czysta logika bez wxPython. Lekcje to pary (nazwa, tekst) w kolejności
programu, historia to wpisy z wyniki.jsonl. Plan ma najwyżej trzy kroki:
rozgrzewkę, trudne znaki i lekcję.
"""

from collections import namedtuple
from datetime import date

import cwiczenia_adaptacyjne
import statystyki as zestawienia
import wymowa

PROG_ZALICZENIA = 95  # celność, od której lekcja jest zaliczona
PROG_POWTORKI = 90  # poniżej tej celności warto od razu powtórzyć
# Tryb na czas zapisuje wynik także po jednym znaku, więc liczy się też długość.
PELNA_CZESC = 0.9
CEL_MINUT = 15
NAJWIECEJ_ZNAKOW = 3
DNI_DO_POWTORKI = 7  # po tylu dniach zaliczona lekcja prosi o powtórkę

# rodzaj: "lekcja" (wtedy pole lekcja to jej nazwa) albo "trening".
Krok = namedtuple("Krok", "rodzaj lekcja tytul powod")


def _sprawdzone(historia):
    """Poprawne wpisy razem z grą. Plan sprawdza historię tylko raz."""
    return zestawienia.poprawne_wpisy(historia, z_gra=True)


# Po zmianie zestawu lekcji osoba nie może stracić tego, co już zaliczyła.
DAWNE_NAZWY = {
    "Cyfry po trzycyfrowo": "Liczby trzycyfrowe",
    "Znoski w słowach": "Ogonki w słowach",
    "Znoski i kreski razem": "Ogonki i kreski razem",
    "W pociagu: bilet": "W pociągu: bilet",
    "W pociagu: wagon": "W pociągu: wagon",
    "W pociagu: przesiadka": "W pociągu: przesiadka",
    "W pociagu: opoznienie": "W pociągu: opóźnienie",
    "W hotelu: usluga": "W hotelu: obsługa",
    "Na basenie: bezpieczenstwo": "Na basenie: bezpieczeństwo",
    "Na basenie: plywanie": "Na basenie: pływanie",
    "Na basenie: sprzet": "Na basenie: sprzęt",
    "U fryzjera: strzyzenie": "U fryzjera: strzyżenie",
    "U fryzjera: usluga": "U fryzjera: usługa",
    "U dentysty: wsad": "U dentysty: wypełnienie",
    "Przecinki: przed spójnikiem i": "Przecinki: bez przecinka przed i",
    "Wielkie litery: honoryfikatywa": "Wielkie litery: zwroty grzecznościowe",
    "Finał 1: list od wnuczki": "Finał 1: list od wnuka",
    "Ogonki: male e z ogonkiem": "Ogonki: małe e z ogonkiem",
    "Ogonki: male a z ogonkiem": "Ogonki: małe a z ogonkiem",
    "Ogonki: wielkie ogonki": "Polskie znaki: wielkie litery",
    "Ogonki: ć": "Kreska: ć",
    "Ogonki: ń": "Kreska: ń",
    "Ogonki: ł": "Ukośna kreska: ł",
    "Ogonki: ś": "Kreska: ś",
    "Ogonki: ź": "Kreska: ź",
    "Ogonki: ż": "Kropka: ż",
    "Ogonki: ó": "Kreska: ó",
    "Finka: dyktando z polskimi znakami": "Finał: dyktando z polskimi znakami",
    "Domknięcia: końcówki -ka": "Końcówki: -ka",
    "Domknięcia: końcówka -ek": "Końcówki: -ek",
    "Liczby: kardynalne": "Liczby: główne",
    "Budowa zdania: zdanie powiększone": "Budowa zdania: zdanie rozwinięte",
}
# Gdy zmienił się sam temat, reszta nazwy po dwukropku zostaje.
DAWNE_TEMATY = {
    "Domknięcia": "Końcówki",
    "Przystanki": "Sylaby",
    "Czyny dnia": "Codzienne czynności",
    "Środowisko przyrody": "Środowisko",
    "W fitness": "W klubie fitness",
    "W klubie": "W klubie sportowym",
    "Na strudze": "Nad strugą",
    "Na przeprawie": "Na promie",
}
# Długości tekstów sprzed zmiany, gdy nowy tekst pod tą nazwą jest dłuższy.
DAWNE_DLUGOSCI = {
    "Liczby trzycyfrowe": 43,
    "Ogonki w słowach": 50,
    "Ogonki i kreski razem": 47,
    "Znaki interpunkcyjne": 50,
    "Najczęstsze polskie słowa": 49,
    "Krótkie słowa": 37,
    "Windows: Eksplorator plików": 104,
}


def nowa_nazwa(nazwa):
    """Dzisiejsza nazwa lekcji, która kiedyś nazywała się inaczej, albo None."""
    temat, _, reszta = nazwa.partition(": ")
    if nazwa not in DAWNE_NAZWY and temat in DAWNE_TEMATY:
        return "{}: {}".format(DAWNE_TEMATY[temat], reszta)
    return DAWNE_NAZWY.get(nazwa)


def _pod_nowa_nazwa(wpis, nazwy):
    """Wpis sprzed zmiany nazwy lekcji liczy się do lekcji o nowej nazwie."""
    nowa = nowa_nazwa(wpis["lekcja"])
    if nowa in nazwy and wpis["lekcja"] not in nazwy:
        return dict(wpis, lekcja=nowa)
    return wpis


def _wpisy_lekcji(sprawdzone, nazwy):
    """Wpisy dotyczące lekcji z listy, od najstarszego. Bez gry i treningu."""
    return [w for w in (_pod_nowa_nazwa(w, nazwy) for w in sprawdzone)
            if w["lekcja"] in nazwy
            and w["tryb"] not in ("trening", "klawiatura")]


def _cala(wpis, dlugosci):
    """Czy przepisano (prawie) całą lekcję. Stare wpisy bez liczby znaków: tak."""
    return (not wpis["znaki"]
            or wpis["znaki"] >= PELNA_CZESC * dlugosci[wpis["lekcja"]]
            or wpis["znaki"] == DAWNE_DLUGOSCI.get(wpis["lekcja"]))


def zaliczone(historia, lekcje):
    """Nazwy lekcji przepisanych choć raz w całości z celnością co najmniej 95%."""
    dlugosci = {nazwa: len(tekst) for nazwa, tekst in lekcje}
    return _zdane(_wpisy_lekcji(_sprawdzone(historia), set(dlugosci)),
                  dlugosci)


def ostatnia_zaliczona(historia, lekcje):
    """Nazwa ostatniej pełnej lekcji z trafnością na progu zaliczenia."""
    dlugosci = {nazwa: len(tekst) for nazwa, tekst in lekcje}
    wpisy = _wpisy_lekcji(_sprawdzone(historia), set(dlugosci))
    return next((w["lekcja"] for w in reversed(wpisy)
                 if w["celnosc"] >= PROG_ZALICZENIA and _cala(w, dlugosci)), "")


def _zdane(wpisy, dlugosci):
    return {w["lekcja"] for w in wpisy
            if w["celnosc"] >= PROG_ZALICZENIA and _cala(w, dlugosci)}


def sekundy_dzisiaj(historia, dzisiaj=None):
    """Czas wszystkich ćwiczeń z podanego dnia, razem z grą."""
    return _sekundy(_sprawdzone(historia), dzisiaj or date.today())


def _sekundy(sprawdzone, dzisiaj):
    return sum(w["czas_s"] for w in sprawdzone
               if w["data"] and w["data"].date() == dzisiaj)


def _procent(wartosc):
    return "{}%".format(zestawienia.liczba(wartosc))


def _krok_lekcji(wpisy, dlugosci, nazwy, zdane):
    """Która lekcja teraz i dlaczego."""
    def krok(nazwa, tytul, powod):
        return Krok("lekcja", nazwa, "{}: {}".format(tytul, nazwa), powod)

    if not wpisy:
        return krok(nazwy[0], "Pierwsza lekcja",
                    "Zacznij od początku. Pisz spokojnie, liczy się celność.")
    ostatni = wpisy[-1]
    nazwa = ostatni["lekcja"]
    if nazwa not in zdane:
        if ostatni["celnosc"] < PROG_POWTORKI:
            return krok(nazwa, "Jeszcze raz",
                        "Ostatnia celność: {}. Pisz wolniej.".format(
                            _procent(ostatni["celnosc"])))
        if not _cala(ostatni, dlugosci):
            return krok(nazwa, "Dokończ", "Ostatnio przepisana tylko część "
                        "lekcji. Przepisz ją do końca.")
        return krok(nazwa, "Dokończ", "Ostatnia celność: {}, do zaliczenia "
                    "potrzeba {}.".format(_procent(ostatni["celnosc"]),
                                          _procent(PROG_ZALICZENIA)))
    start = nazwy.index(nazwa)
    for przesuniecie in range(1, len(nazwy)):
        kandydat = nazwy[(start + przesuniecie) % len(nazwy)]
        if kandydat not in zdane:
            cwiczona = any(w["lekcja"] == kandydat for w in wpisy)
            return krok(kandydat, "Następna lekcja",
                        "Jeszcze niezaliczona." if cwiczona
                        else "Nowa lekcja.")
    najlepsze = {}
    for wpis in wpisy:
        if wpis["celnosc"] >= PROG_ZALICZENIA and _cala(wpis, dlugosci):
            najlepsze[wpis["lekcja"]] = max(
                najlepsze.get(wpis["lekcja"], 0), wpis["predkosc"])
    wolna = min(najlepsze, key=najlepsze.get)
    return krok(wolna, "Popraw tempo",
                "Wszystkie lekcje zaliczone. Tu najlepszy wynik to {}.".format(
                    zestawienia.tempo(najlepsze[wolna])))


def _krok_treningu(historia, lekcje):
    """Krok z trudnymi znakami albo None, gdy nie ma czego ćwiczyć."""
    pary = cwiczenia_adaptacyjne.trudnosci(historia, dict(lekcje))
    znaki = [z for z, _ in pary
             if cwiczenia_adaptacyjne.jak_wpisac(z)][:NAJWIECEJ_ZNAKOW]
    if not znaki:
        return None
    return Krok("trening", None,
                "Trudne znaki: " + ", ".join(
                    wymowa.nazwa_znaku(z) for z in znaki),
                "Krótkie ćwiczenia z klawiszami, które sprawiają kłopot.")


def _rozgrzewka(wpisy, nazwy, zdane, glowna, dzisiaj):
    """Krok z dobrze znaną lekcją albo None.

    Najpierw zaliczona lekcja najdłużej nieruszana (co najmniej tydzień),
    a gdy takiej nie ma, ostatnio zaliczona. Wpisy bez daty i z datą
    z przyszłości nie liczą się do dni.
    """
    ostatnio = {}
    for wpis in wpisy:
        dzien = wpis["data"] and wpis["data"].date()
        if dzien and dzien <= dzisiaj:
            nazwa = wpis["lekcja"]
            ostatnio[nazwa] = max(ostatnio.get(nazwa, dzien), dzien)
    najwiecej, wybrana = 0, None
    for nazwa in nazwy:  # przy remisie wygrywa wcześniejsza w kursie
        if nazwa in zdane and nazwa != glowna and nazwa in ostatnio:
            dni = (dzisiaj - ostatnio[nazwa]).days
            if dni > najwiecej:
                najwiecej, wybrana = dni, nazwa
    if najwiecej >= DNI_DO_POWTORKI:
        powod = "Ostatnio {} {} temu. Krótka powtórka.".format(
            najwiecej, zestawienia.odmien(najwiecej, "dzień", "dni", "dni"))
    else:
        wybrana = next((w["lekcja"] for w in reversed(wpisy)
                        if w["lekcja"] in zdane and w["lekcja"] != glowna),
                       None)
        powod = "Dobrze znana lekcja na początek dnia."
    if wybrana is None:
        return None
    return Krok("lekcja", wybrana, "Rozgrzewka: " + wybrana, powod)


def plan(historia, lekcje, dzisiaj=None):
    """Lista kroków na teraz. Bez lekcji zwraca pustą listę."""
    nazwy = [nazwa for nazwa, _ in lekcje]
    if not nazwy:
        return []
    dzisiaj = dzisiaj or date.today()
    historia = zestawienia.migawka(historia)
    sprawdzone = _sprawdzone(historia)
    wpisy = _wpisy_lekcji(sprawdzone, set(nazwy))
    dlugosci = {nazwa: len(tekst) for nazwa, tekst in lekcje}
    zdane = _zdane(wpisy, dlugosci)
    glowny = _krok_lekcji(wpisy, dlugosci, nazwy, zdane)
    kroki = []
    if not _sekundy(sprawdzone, dzisiaj):
        rozgrzewka = _rozgrzewka(wpisy, nazwy, zdane, glowny.lekcja, dzisiaj)
        if rozgrzewka:
            kroki.append(rozgrzewka)
    trening = _krok_treningu(historia, lekcje)
    if trening:
        kroki.append(trening)
    kroki.append(glowny)
    return kroki


def postep_poziomow(historia, lekcje, dzial):
    """{poziom: zdanie o zaliczonych} w kolejności kursu.

    dzial(nazwa) zwraca (poziom, temat) lekcji.
    """
    zdane = zaliczone(historia, lekcje)
    poziomy = {}
    for nazwa, _ in lekcje:
        poziomy.setdefault(dzial(nazwa)[0], []).append(nazwa in zdane)
    return {poziom: "{}: zaliczone {} z {}.".format(poziom, sum(lista), len(lista))
            for poziom, lista in poziomy.items()}


def opis_postepu(historia, lekcje, dzisiaj=None, cel_minut=CEL_MINUT):
    """Kilka linii o postępach, po jednej informacji w linii."""
    dzisiaj = dzisiaj or date.today()
    # logika.py oddaje ustawienia bez sprawdzania, więc pilnujemy się tutaj.
    if type(cel_minut) is not int or cel_minut < 1:
        cel_minut = CEL_MINUT
    historia = zestawienia.migawka(historia)
    linie = ["Zaliczone lekcje: {} z {}.".format(
        len(zaliczone(historia, lekcje)), len({n for n, _ in lekcje}))]
    sekundy = sekundy_dzisiaj(historia, dzisiaj)
    cel = "{} {}".format(cel_minut, zestawienia.odmien(
        cel_minut, "minuta", "minuty", "minut"))
    if sekundy >= cel_minut * 60:
        linie.append("Cel na dzisiaj osiągnięty: {}.".format(
            zestawienia.czas_po_polsku(sekundy)))
    elif sekundy:
        linie.append("Czas ćwiczeń dzisiaj: {}. Cel: {}.".format(
            zestawienia.czas_po_polsku(sekundy), cel))
    else:
        linie.append("Dzisiaj: jeszcze bez ćwiczeń. Cel: {}.".format(cel))
    dni = zestawienia.dni_z_rzedu(historia, dzisiaj)
    if dni > 1:
        linie.append("Dni z rzędu: {}.".format(dni))
    return "\n".join(linie)
