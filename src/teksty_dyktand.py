"""Teksty do dyktand w czterech poziomach i dobór poziomu. Bez wx."""

import random

import statystyki as zestawienia

# (nazwa mówiona, teksty). Poziom 1 to tylko rząd podstawowy, poziom 2 bez
# polskich i wielkich liter, poziom 3 z polskimi literami, poziom 4 z
# wielkimi literami, interpunkcją i liczbami.
POZIOMY = (
    ("Rząd podstawowy", (
        "ala da asa las dla jaja sad fala gala",
        "kasa lada sala skala klasa flaga hala",
        "dal jak las asa fala sad dla skala gala",
        "jaka sala gala klasa lada kasa flaga dal",
        "sad las hala gala ala jak dal kasa fala",
        "gaj sad las hak sak gad dal las",
        "kajak fajka halka flaga saga salsa",
        "aga da dla asa flaga a ala sak",
        "halka kasa sala gala flaga kajak",
        "dal las gaj sad hala skala fala",
        "jak ada gada a ala da asa sak",
        "salsa gala fajka flaga halka hak",
        "klasa fala laska gaja saga",
    )),
    ("Proste zdania", (
        "mama ma nowy dom. tata robi obiad.",
        "kot siedzi na sofie. pies biega po ogrodzie.",
        "ola czyta bajki. janek maluje domek.",
        "rano pijemy kakao i jemy kanapki z serem.",
        "latem jedziemy nad morze. tam gramy w badmintona.",
        "adam gra w piki. ewa pisze list do babci.",
        "w niedziele robimy spacer po parku.",
        "kasia ma psa i dwa koty.",
        "za domem stoi drewniany domek.",
        "wieczorem czytamy bajki i pijemy mleko.",
        "tata naprawia stary rower.",
        "na obiad jemy makaron z serem.",
        "bocian stoi na dachu i klekocze.",
        "ola i adam grali w warcaby.",
        "nasz pies biega po lesie.",
        "mama kupuje warzywa na targu.",
        "dziadek hoduje pomidory w ogrodzie.",
        "autobus czeka na przystanku.",
        "po obiedzie idziemy na lody.",
        "bocian wraca w marcu do gniazda.",
        "siostra gra na pianinie. brat gra na flecie.",
        "po pracy tata odpoczywa na kanapie.",
        "sowa poluje nocami na myszy.",
    )),
    ("Polskie litery", (
        "żółta łódź płynie wolno po rzece.",
        "jesienią spadają liście i wieją chłodne wiatry.",
        "w środę upieczemy pączki z różą.",
        "gęś i kaczka pływają po stawie.",
        "źródło w górach ma zimną, czystą wodę.",
        "dziadek słucha radia i pije gorącą herbatę.",
        "mój sąsiad hoduje pszczoły i sprzedaje miód.",
        "chcę być w domu przed końcem dnia.",
        "wróbel ćwierka na gałęzi przed oknem.",
        "mąż niesie ciężką skrzynkę śliwek.",
        "słońce świeci, więc suszę pościel.",
        "jeż śpi pod liśćmi aż do wiosny.",
        "koń pije świeżą wodę ze źródła.",
        "łabędź płynie obok żółtej łódki.",
        "późnym wieczorem księżyc świeci nad łąką.",
        "babcia piecze drożdżówkę z jagodami.",
        "żaby rechoczą w stawie po zmroku.",
        "wiewiórka chowa orzechy pod dębem.",
        "mróz maluje wzory na szybach.",
        "dzięcioł stuka w korę starej sosny.",
    )),
    ("Interpunkcja i liczby", (
        "Pociąg do Gdańska odjeżdża o 7:45 z peronu 3.",
        "Czy Zosia kupiła chleb, masło i 6 jajek?",
        "Uwaga! W piątek, 12 maja, sklep będzie zamknięty.",
        "Bilet kosztuje 25 złotych, a ulgowy tylko 15.",
        "Kraków, Łódź i Wrocław to duże miasta w Polsce.",
        "Zadzwoń jutro po 18; będę już w domu.",
        "Ala powiedziała: \"Wrócę przed obiadem\".",
        "Dzień dobry! Czy ten autobus jedzie do Łodzi?",
        "Mamy 3 koty, 2 psy i 1 papugę.",
        "Lekarz przyjmuje od 8:00 do 15:30.",
        "Adres: ulica Długa 17, mieszkanie 4.",
        "Czy możesz mi pomóc? Tak, oczywiście!",
        "W tym roku przeczytamy 24 książki.",
        "Mój adres to ola@example.org, napisz jutro.",
        "Cena biletu: 12,50 zł (ulgowy 6,25 zł).",
        "Wizyta u dentysty: 3 lutego o 14:20.",
        "Czy to Twój parasol? Nie, to Ani.",
        "Kup: mleko, 10 jajek, 2 bułki i ser.",
        "Rabat 20% obowiązuje do 31 marca.",
    )),
)

PROG_W_GORE = 95.0
PROG_W_DOL = 70.0


def nazwy_poziomow():
    return [nazwa for nazwa, _ in POZIOMY]


def popraw_poziom(poziom):
    """Numer poziomu od 1; zła wartość daje 1."""
    if isinstance(poziom, bool) or not isinstance(poziom, int):
        return 1
    return max(1, min(len(POZIOMY), poziom))


def nazwa_wpisu(poziom):
    """Nazwa zapisywana w historii jako "lekcja"."""
    poziom = popraw_poziom(poziom)
    return "Dyktando, poziom {}: {}".format(poziom, POZIOMY[poziom - 1][0])


def wybierz(poziom, uzyte=(), ziarno=None):
    """Tekst z poziomu, w miarę możliwości spoza ostatnio użytych."""
    teksty = POZIOMY[popraw_poziom(poziom) - 1][1]
    wolne = [t for t in teksty if t not in set(uzyte)]
    if not wolne:
        ostatni = list(uzyte)[-1] if uzyte else None
        wolne = [t for t in teksty if t != ostatni]
    if not wolne:
        # Wszystkie teksty poziomu były użyte, a poziom ma ich jeden.
        wolne = list(teksty)
    return random.Random(ziarno).choice(wolne)


def dobierz_poziom(historia):
    """Zwraca (poziom, zdanie do powiedzenia) na podstawie historii.

    Dwa ostatnie dyktanda na tym samym poziomie z celnością od 95% podnoszą
    poziom. Ostatnie dyktando poniżej 70% go obniża.
    """
    numery = {nazwa_wpisu(i): i for i in range(1, len(POZIOMY) + 1)}
    moje = [(numery[w["lekcja"]], w["celnosc"])
            for w in zestawienia.poprawne_wpisy(historia)
            if w["lekcja"] in numery and w["celnosc"] is not None]
    if not moje:
        return 1, "Zaczynamy od poziomu 1: {}.".format(POZIOMY[0][0])
    poziom, celnosc = moje[-1]
    nowy, powod = poziom, "Zostajemy na poziomie"
    if celnosc < PROG_W_DOL and poziom > 1:
        nowy, powod = poziom - 1, "Wracamy na chwilę na poziom"
    elif poziom < len(POZIOMY) and len(moje) >= 2 and moje[-2][0] == poziom \
            and min(celnosc, moje[-2][1]) >= PROG_W_GORE:
        nowy, powod = poziom + 1, "Świetnie ci idzie. Przechodzimy na poziom"
    return nowy, "{} {}: {}.".format(powod, nowy, POZIOMY[nowy - 1][0])
