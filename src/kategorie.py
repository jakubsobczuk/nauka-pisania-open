"""Program kursu: poziomy, tematy i kolejność plików z lekcjami.

Kolejność wpisów to kolejność lekcji w programie, z której korzystają Ctrl+N
i „Co dalej?”. Lekcja nie może wymagać znaków, których uczy późniejszy plik.
Plik spoza list trafia do poziomu „Miejsca i sytuacje”, według numeru
w nazwie, więc lekcji o nowym miejscu nie trzeba tu dopisywać.
"""

import re

RESZTA = "Miejsca i sytuacje"
KURS = (
    ("Klawisze", (
        "00_pierwsze_klawisze", "00_podstawy", "10_rzedy", "20_slowa")),
    ("Polskie znaki, wielkie litery i cyfry", (
        "30_polskie", "35_wielkie_litery", "40_cyfry_interpunkcja",
        "70_polskie_znaki", "71_polskie_znaki", "68_wielkie_literki")),
    ("Zdania i znaki specjalne", (
        "50_zdania", "107_budowa_zdania", "67_przecinki", "77_spojniki",
        "55_znaki_specjalne", "69_cytowanie", "65_dane_i_skroty")),
    ("Ortografia i gramatyka", (
        "66_ortografia", "73_przystanki", "72_domkniecia", "74_czasowniki",
        "75_przymiotniki", "76_zaimki", "70_synonimy", "78_liczby", "79_daty",
        "99_pytania_i_odpowiedzi")),
    ("Słownictwo", (
        "81_dom_i_rodzina", "95_szkola_i_klasa", "82_zawody", "108_czyny_dnia",
        "92_cialo_i_zdrowie", "94_emocje_i_uczucia", "90_ubrania",
        "88_kuchnia_jedzenie", "91_owoce_i_warzywa", "85_sklep",
        "80_pogoda", "96_przyroda_i_krajobraz", "106_srodowisko",
        "83_zwierzeta", "105_farma_i_wies", "104_morze_i_ryby",
        "93_kolory_i_ksztalty", "89_miasto_i_ulice",
        "100_transport_i_komunikacja", "84_podroze", "101_bezpieczenstwo",
        "87_sport", "98_muzyka_i_sztuka", "102_kino_i_teatr",
        "97_swiet_a_i_uroczystosci", "103_rzemiosla_i_narzedzia",
        "86_technologia")),
    (RESZTA, ()),
    ("Długie teksty", ("60_teksty_z_zycia", "70_finalne_teksty")),
)
# Tematy plików, w których nazwy lekcji nie zaczynają się od „Temat: ”.
TEMATY = {
    "00_pierwsze_klawisze": "Pierwsze klawisze",
    "00_podstawy": "Rzędy klawiszy",
    "10_rzedy": "Pary i rzędy",
    "20_slowa": "Pierwsze słowa",
    "30_polskie": "Polskie znaki",
    "35_wielkie_litery": "Wielkie litery",
    "40_cyfry_interpunkcja": "Cyfry i interpunkcja",
    "70_polskie_znaki": "Polskie znaki po kolei",
    "71_polskie_znaki": "Polskie znaki w zdaniach",
    "68_wielkie_literki": "Wielkie litery w zdaniach",
    "50_zdania": "Proste zdania",
    "55_znaki_specjalne": "Znaki specjalne",
    "70_finalne_teksty": "Finał kursu",
}
MOJE = "Moje lekcje"

_MIEJSCE = {plik: (poziom, numer) for poziom, (_, pliki) in enumerate(KURS)
            for numer, plik in enumerate(pliki)}
_POZIOM_RESZTY = [nazwa for nazwa, _ in KURS].index(RESZTA)
POZIOMY = tuple("{}. {}".format(i, nazwa) for i, (nazwa, _) in enumerate(KURS, 1))


def kolejnosc(plik):
    """Klucz do sortowania plików; plik to nazwa bez końcówki .txt."""
    if plik in _MIEJSCE:
        return (*_MIEJSCE[plik], plik)
    numer = re.match(r"\d+", plik)
    return (_POZIOM_RESZTY, int(numer.group()) if numer else 10 ** 6, plik)


def dzial(nazwa, plik):
    """(poziom, temat) lekcji z podanego pliku programu."""
    temat = TEMATY.get(plik) or nazwa.partition(": ")[0]
    return POZIOMY[kolejnosc(plik)[0]], temat
