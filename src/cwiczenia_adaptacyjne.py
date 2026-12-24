"""Dobór ćwiczeń na podstawie najtrudniejszych znaków użytkownika.

Czysta logika bez wx. Świeże błędy ważą więcej niż stare, a bezbłędne
przepisanie znaku szybko zdejmuje go z listy. Plan składa się z krótkich
ćwiczeń: rozgrzewka na znak, porównanie z podobnym znakiem i słowa.

Układ klawiatury: polski programisty, klasyczne przypisanie palców.
"""

from collections import namedtuple

import generator
import statystyki as zestawienia
import wymowa

Cwiczenie = namedtuple("Cwiczenie", "nazwa tekst instrukcja")

PROG = 0.3  # słabsze ślady błędów uznajemy za opanowane

_PALCE = {
    "lewy mały palec": "1qaz`",
    "lewy serdeczny palec": "2wsx",
    "lewy środkowy palec": "3edc",
    "lewy wskazujący palec": "45rtfgvb",
    "prawy wskazujący palec": "67yuhjnm",
    "prawy środkowy palec": "8ik,",
    "prawy serdeczny palec": "9ol.",
    "prawy mały palec": "0p;/-=[]'\\",
}
_RZEDY = {
    "rząd cyfr": "`1234567890-=",
    "rząd górny": "qwertyuiop[]\\",
    "rząd podstawowy": "asdfghjkl;'",
    "rząd dolny": "zxcvbnm,./",
}
_Z_SHIFTEM = dict(zip('~!@#$%^&*()_+{}|:"<>?', "`1234567890-=[]\\;',./"))
_Z_ALTEM = {"ą": "a", "ć": "c", "ę": "e", "ł": "l", "ń": "n", "ó": "o",
            "ś": "s", "ź": "x", "ż": "z", "€": "u"}
_BEZ_OGONKA = {"ą": "a", "ć": "c", "ę": "e", "ł": "l", "ń": "n", "ó": "o",
               "ś": "s", "ź": "z", "ż": "z"}


def _palec_i_rzad(klawisz):
    palec = next((n for n, znaki in _PALCE.items() if klawisz in znaki), "")
    rzad = next((n for n, znaki in _RZEDY.items() if klawisz in znaki), "")
    return "{}, {}".format(palec, rzad) if palec and rzad else ""


def kombinacja_klawiszy(znak):
    """Fizyczny klawisz i modyfikatory dla polskiego programisty."""
    if znak == " ":
        return " ", ()
    if not znak or len(znak) != 1:
        return "", ()
    maly = znak.lower()
    z_shiftem = znak != maly
    if znak in _Z_SHIFTEM:
        maly, z_shiftem = _Z_SHIFTEM[znak], True
    z_altem = maly in _Z_ALTEM
    klawisz = _Z_ALTEM.get(maly, maly)
    miejsce = _palec_i_rzad(klawisz)
    if not miejsce:
        return "", ()
    czesci = []
    if z_altem:
        czesci.append("prawy Alt")
    if z_shiftem:
        czesci.append("prawy Shift" if miejsce.startswith("lewy")
                      else "lewy Shift")
    return klawisz, tuple(czesci)


def jak_wpisac(znak):
    """Zdanie: którym palcem i z czym wpisać znak. Nieznany znak daje ""."""
    if znak == " ":
        return "Spacja: kciuk."
    klawisz, czesci = kombinacja_klawiszy(znak)
    if not klawisz:
        return ""
    miejsce = _palec_i_rzad(klawisz)
    nazwa = wymowa.nazwa_znaku(znak)
    if czesci:
        return "{}: {} i klawisz {}, {}.".format(
            nazwa[0].upper() + nazwa[1:], " oraz ".join(czesci),
            wymowa.nazwa_znaku(klawisz), miejsce)
    return "{}: {}.".format(nazwa[0].upper() + nazwa[1:], miejsce)


def trudnosci(historia, teksty=None, rozpad=0.85):
    """Lista par (znak, waga), od najtrudniejszego.

    historia: wpisy z wyniki.jsonl z polem bledy_znaki.
    teksty: opcjonalny słownik nazwa lekcji -> tekst; pozwala zauważyć,
    że znak był w lekcji i wyszedł bez błędu.
    """
    teksty = teksty or {}
    wagi = {}
    for wpis in zestawienia.poprawne_wpisy(historia, z_gra=True):
        bledy = wpis["bledy_znaki"]
        tekst = teksty.get(wpis["lekcja"], "")
        for znak in wagi:
            wagi[znak] *= rozpad
            if znak not in bledy and znak in tekst:
                wagi[znak] *= 0.5
        for znak, ile in bledy.items():
            wagi[znak] = wagi.get(znak, 0.0) + ile
    pary = [(z, round(w, 2)) for z, w in wagi.items() if w >= PROG]
    return sorted(pary, key=lambda p: (-p[1], p[0]))


def podobny_znak(znak):
    """Znak, z którym warto porównać: bez ogonka, mała litera albo sąsiad."""
    if znak in _BEZ_OGONKA:
        return _BEZ_OGONKA[znak]
    if znak != znak.lower():
        return znak.lower()
    for rzad in ("qwertyuiop", "asdfghjkl;", "zxcvbnm,./", "1234567890"):
        if znak in rzad:
            i = rzad.index(znak)
            return rzad[i + 1] if i + 1 < len(rzad) else rzad[i - 1]
    return ""


def _rozgrzewka(znak):
    if znak == " ":
        return "a a a s s s ala ma kota i dom"
    pary = ("a", "s") if znak.lower() != "a" else ("s", "l")
    ciagi = [znak * 3, znak * 3] + [p + znak for p in pary for _ in (0, 1)]
    return " ".join(ciagi)


def _porownanie(znak, drugi):
    a, b = znak, drugi
    return " ".join([a + b, b + a, a + a + b, b + b + a, a + b + a, b + a + b])


def _jak_oba(a, b):
    """Palce dla pary znaków; wspólne miejsce mówimy raz, nie dwa razy."""
    pierwszy, drugi = jak_wpisac(a), jak_wpisac(b)
    miejsce = pierwszy.partition(": ")[2]
    # Spacja, Shift i Alt mają własne zdania, ich nie sklejamy.
    if (miejsce and drugi.partition(": ")[2] == miejsce
            and miejsce.startswith(("lewy ", "prawy "))
            and " klawisz " not in miejsce):
        return "{} i {}: {}".format(
            pierwszy.partition(":")[0], drugi.partition(":")[0], miejsce)
    return pierwszy + " " + drugi


def plan_cwiczen(trudne, ziarno=None, maks_znakow=3):
    """Lista ćwiczeń (nazwa, tekst, instrukcja) dla najtrudniejszych znaków.

    trudne: pary (znak, waga), na przykład z trudnosci(). Pomija znaki,
    których nie da się wpisać na tej klawiaturze. Bez danych zwraca [].
    """
    znaki = [z for z, waga in trudne or []
             if waga > 0 and jak_wpisac(z)][:max(maks_znakow, 0)]
    plan = []
    for znak in znaki:
        nazwa = wymowa.nazwa_znaku(znak)
        plan.append(Cwiczenie("Rozgrzewka: " + nazwa, _rozgrzewka(znak),
                              jak_wpisac(znak)))
        drugi = podobny_znak(znak)
        if drugi:
            plan.append(Cwiczenie(
                "Porównanie: {} i {}".format(nazwa, wymowa.nazwa_znaku(drugi)),
                _porownanie(znak, drugi),
                _jak_oba(znak, drugi)))
    wagi = dict(trudne or [])
    slowa = generator.generuj_cwiczenie(
        [(z, wagi[z]) for z in znaki], generator.SLOWA, 70, ziarno)
    if slowa:
        plan.append(Cwiczenie(
            "Słowa z trudnymi znakami", slowa,
            "Ćwiczone znaki: {}.".format(", ".join(
                wymowa.nazwa_znaku(z) for z in znaki if z != " "))))
    return plan


def opis_planu(plan):
    """Zapowiedź planu do przeczytania."""
    if not plan:
        return "Najpierw ukończ kilka lekcji, wtedy dobiorę ćwiczenia."
    return "Liczba ćwiczeń: {}. Pierwsze: {}. {}".format(
        len(plan), plan[0].nazwa, plan[0].instrukcja)
