"""Generator ćwiczeń ze znaków, które sprawiają najwięcej kłopotu.

Czysta logika bez wx. Wejściem są pary (znak, liczba błędów), takie jak
"trudne_znaki" ze statystyk historii.
"""

import random

_SAMOGLOSKI = "aoeiuy"

# Domyślny zestaw słów. Obejmuje polskie znaki i rzadkie litery (q, v, x).
SLOWA = (
    "ala ale aparat auto babcia bajka balon banan bank beczka biały biurko "
    "blisko bluza bocian brat broda brzeg buda budzik burza but cebula cena "
    "chata chleb chmura chwila ciasto cicho ciemny ciepło cisza córka cukier "
    "cyfra czas czapka czarny człowiek czoło ćma dach dalej deska deszcz "
    "długi dobry dom droga drzewo drzwi dużo dym dzban dzień dziecko dzięki "
    "dźwig echo ekran fala farba fasola figa film flaga foka fotel gaj gałąź "
    "garnek gazeta gęś gęsty głos głowa gniazdo godzina góra gra grosz grunt "
    "grzyb guzik gwiazda hak hala hamak harfa herbata hotel huta igła iskra "
    "jabłko jagoda jajko jak jasny jeden jesień jezioro jeż język kaczka kajak "
    "kamień kanapa kapusta kartka kasza kawa klasa klawisz klej klucz kłos "
    "kobieta koc koło komin koń kosz kość kot koza kraj krew krok krowa kruk "
    "krzak krzesło książka kubek kuchnia kula kura kwiat lalka lampa las lato "
    "lekcja lewy liść lipa lis list litera lody lot lód lubię ładny łąka łódź "
    "łóżko łyżka mak malina mała mama mapa marzec masło maszyna mąka mecz "
    "miasto miejsce miód miś młody młotek mleko mocny moda mokry morze most "
    "motyl mówi mróz mrówka mucha mysz nauka niebo niedziela nić noc noga nos "
    "nowy nóż obraz obiad ogień ogród okno oko olej ono orzech osa osiem ósmy "
    "owca owoc pająk palec pan papier para park pas pasek pączek pięć piec "
    "pies pióro piłka pisać piwnica plac plaża płot płyta pociąg pole pora "
    "poduszka pokój potok praca prawy prosto ptak pudełko pyszny quiz rada rak "
    "rama ranek ręka robot rodzina rok rosa rower róg róża ruch ryba rynek "
    "rzeka rzecz sad sala sam sanki ser serce siano siedem silny siódmy sito "
    "skała skarb słoik słoma słońce słowo słuch smak smok sok sowa spacer "
    "sport stacja stary statek stół strona strumyk sufit sukienka susza swój "
    "syn sypki szafa szalik szary szczotka szkło szkoła sznur szybko ściana "
    "ślad ślimak śmiech śnieg środa świat świeca tablica taczka tak talerz "
    "tama taras tata taxi teatr teczka tekst telefon tor tort tory trawa trzy "
    "tulipan twarz tydzień ucho ulica uroda usta video wada waga walizka wanna "
    "warzywo wąż wczoraj wesoły wiadro wiatr widok wieczór wieś wilk wiosna "
    "woda worek wóz wróbel wysoki zabawa zając zamek zapałka zboże zdanie "
    "zegar zeszyt ziarno zielony ziemia zima złoto zły znak zupa źle źródło "
    "żaba żagiel żal żar żart żelazo żmija żona żółty żółw życie żyrafa"
).split()


def _wagi(trudne):
    """Słownik znak -> liczba błędów; pomija białe znaki i śmieci."""
    wagi = {}
    for para in trudne or []:
        try:
            znak, liczba = para
            liczba = float(liczba)
        except (TypeError, ValueError):
            continue
        if not isinstance(znak, str) or len(znak) != 1 or znak.isspace():
            continue
        if 0 < liczba < float("inf"):
            wagi[znak] = wagi.get(znak, 0) + liczba
    return wagi


def _sylaby(znak):
    """Krótkie ciągi z danym znakiem, gdy brakuje prawdziwych słów."""
    partnerzy = "123456" if znak.isdigit() else _SAMOGLOSKI
    ciagi = []
    for partner in partnerzy:
        ciagi.append(znak + partner)
        ciagi.append(partner + znak)
    return list(dict.fromkeys(ciagi))


def _pula(znak, slowa):
    """Słowa do ćwiczenia danego znaku."""
    pula = [s for s in slowa if znak in s]
    if znak.isupper():
        maly = znak.lower()
        pula += [s[0].upper() + s[1:] for s in slowa if s.startswith(maly)]
    if len(pula) < 2:
        pula += _sylaby(znak)
    return list(dict.fromkeys(pula))


def generuj_cwiczenie(trudne, slowa, dlugosc=60, ziarno=None):
    """Zwraca tekst ćwiczenia nie dłuższy niż dlugosc.

    trudne: lista par (znak, liczba błędów); częstszy błąd to częstszy znak.
    slowa: lista słów (może być pusta, na przykład generator.SLOWA).
    ziarno: ten sam numer daje ten sam tekst.
    Co najmniej połowa słów zawiera trudny znak. Bez trudnych znaków zwraca "".
    """
    wagi = _wagi(trudne)
    if not wagi or dlugosc <= 0:
        return ""
    losowanie = random.Random(ziarno)
    slowa = list(dict.fromkeys(
        s for s in slowa or [] if isinstance(s, str) and len(s.split()) == 1
        and s == s.strip()))
    pule = {znak: _pula(znak, slowa) for znak in wagi}
    zwykle = [s for s in slowa if not any(znak in s for znak in wagi)]
    znaki = list(wagi)
    liczby = [wagi[z] for z in znaki]
    wynik = []
    dlugosc_wyniku = 0
    ile_zwyklych = 0
    while True:
        wolne = dlugosc - dlugosc_wyniku - (1 if wynik else 0)
        poprzednie = wynik[-1] if wynik else None
        wybrane = None
        # Zwykłe słowo tylko wtedy, gdy nie przekroczy połowy.
        if ile_zwyklych < len(wynik) - ile_zwyklych and losowanie.random() < 0.35:
            pasuja = [s for s in zwykle if len(s) <= wolne and s != poprzednie]
            if pasuja:
                wybrane = losowanie.choice(pasuja)
                ile_zwyklych += 1
        if wybrane is None:
            pierwszy = losowanie.choices(znaki, weights=liczby)[0]
            for znak in [pierwszy] + [z for z in znaki if z != pierwszy]:
                pasuja = [s for s in pule[znak]
                          if len(s) <= wolne and s != poprzednie]
                if pasuja:
                    wybrane = losowanie.choice(pasuja)
                    break
        if wybrane is None:
            return " ".join(wynik)
        dlugosc_wyniku += len(wybrane) + (1 if wynik else 0)
        wynik.append(wybrane)
