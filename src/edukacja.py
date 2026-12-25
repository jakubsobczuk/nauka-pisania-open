"""Dodatkowe kursy, diagnoza i cele. Logika niezależna od GUI."""

import random
from collections import Counter
from datetime import date, timedelta

import cwiczenia_adaptacyjne as adapt
import plan_nauki
import statystyki as stat
import osiagniecia

TYPY = (("dziecko", "Uczeń / dziecko"), ("dorosly", "Dorosły"),
        ("zaawansowany", "Zaawansowany"))
RECE = (("obie", "Obie ręce"), ("lewa", "Tylko lewa ręka"),
        ("prawa", "Tylko prawa ręka"))
POZIOMY = (("brak", "Jeszcze bez diagnozy"), ("podstawowy", "Podstawowy"),
           ("sredni", "Średnio zaawansowany"), ("zaawansowany", "Zaawansowany"))
CELE_TYG = (15, 30, 45, 60, 75, 90, 120, 150, 210, 300, 420)
CELE_MIES = (60, 120, 180, 240, 300, 360, 480, 600, 840, 1200, 1800)
# Teksty są oddzielone od lekcji podstawowych. Każdy etap jest mierzalny.
KURSY = {
    "palce": ("Palce i rzędy", (
        ("Palec wskazujący lewy", "ffff gggg rrrr tttt vvvv bbbb frft fvfb"),
        ("Palec wskazujący prawy", "jjjj hhhh uuuu yyyy mmmm nnnn jujy jmjn"),
        ("Palce środkowe i serdeczne", "ddd kkk eee iii ccc ,,, sss lll www ooo"),
        ("Małe palce", "aaa ;;; qqq ppp zzz /// 111 000"),
        ("Obie dłonie", "asdf jkl; fj dk sl a; fdsa ;lkj"))),
    "dziecko": ("Szkoła i zabawa", (
        ("Krótkie słowa", "kot pies dom las sok mak rak oko"),
        ("Imiona", "Ala Ola Ada Jan Ewa Kuba Maja"),
        ("Zdania", "Ala ma kota. Ola lubi czytać. Kuba gra w piłkę."),
        ("Liczby", "Mam 3 kredki, 2 zeszyty i 5 książek."),
        ("Polskie litery", "Żaba skacze. Łódź płynie. Ślimak śpi."))),
    "dorosly": ("Codzienna komunikacja", (
        ("Wiadomość", "Dzień dobry, dziękuję za wiadomość. Pozdrawiam."),
        ("Termin", "Spotkanie odbędzie się 15 maja o godzinie 10:30."),
        ("Adres", "ul. Klonowa 12, 00-001 Warszawa"),
        ("Formularz", "Imię i nazwisko: Jan Kowalski, e-mail: jan@example.org"),
        ("Praca", "Proszę o przesłanie dokumentu w formacie PDF."))),
    "zaawansowany": ("Zaawansowane pisanie", (
        ("Znaki i wielkość", "Ala: 45%, 12,5 zł; wynik (A+B) = 17."),
        ("Polskie znaki", "Zażółć gęślą jaźń. Późną jesienią wiatr pędzi liście."),
        ("Interpunkcja", "Czy to już wszystko? Nie, jeszcze trzy: A, B i C!"),
        ("Długi tekst", "Dokładność pisania wynika z regularnego ćwiczenia. Tempo rośnie wraz z automatyzacją ruchów palców."))),
    "kod": ("Programowanie", (
        ("Znaki kodu", "() [] {} <> = == != <= >= + - * / % &"),
        ("Python", "for i in range(10): print(i)"),
        ("Java", "int suma = a + b; System.out.println(suma);"),
        ("JavaScript", "const wynik = (a, b) => a + b;"),
        ("SQL", "SELECT id, nazwa FROM osoby WHERE id = 1;"),
        ("HTML", '<a href="index.html">Link</a>'))),
    "lewa": ("Pisanie jedną ręką: lewa", (
        ("Rząd podstawowy", "aaaa ssss dddd ffff gggg asdfg fdsa"),
        ("Rząd górny", "qqqq wwww eeee rrrr tttt qwert trewq"),
        ("Rząd dolny", "zzzz xxxx cccc vvvv bbbb zxcvb bvcxz"),
        ("Zmiana położenia dłoni", "fdsa jkl; qwer tyui op zxcv bnm"),
        ("Słowa", "dwa raz trzy waza serce drzewo"))),
    "prawa": ("Pisanie jedną ręką: prawa", (
        ("Rząd podstawowy", "hhhh jjjj kkkk llll ;;;; hjkl; ;lkjh"),
        ("Rząd górny", "yyyy uuuu iiii oooo pppp yuiop poiuy"),
        ("Rząd dolny", "nnnn mmmm ,,,, .... //// nm,./ /.,mn"),
        ("Zmiana położenia dłoni", "jkl; fdsa uiop qwert bnm zxcv"),
        ("Słowa", "oko kolo pokój okno komik ul"))),
}
WYBORY_KURSOW = (("auto", "Automatyczny dobór"),) + tuple(
    (k, v[0]) for k, v in KURSY.items())

PROBY = (
    "asdf jkl; ala ma kota dom las sok",
    "Dziś Łukasz kupił 3 książki i 2 zeszyty.",
    "Wynik (12 + 8) = 20; e-mail: test@example.org.",
)


def odleglosc(a, b):
    """Odległość Levenshteina, w tym brakujące i nadmiarowe znaki."""
    poprzedni = list(range(len(b)+1))
    for i, x in enumerate(a, 1):
        nowy = [i]
        for j, y in enumerate(b, 1):
            nowy.append(min(nowy[-1]+1, poprzedni[j]+1,
                            poprzedni[j-1]+(x != y)))
        poprzedni = nowy
    return poprzedni[-1]


def wynik_proby(wzor, tekst, sekundy):
    bledy = odleglosc(wzor, tekst)
    poprawne = max(0, len(wzor)-bledy)
    celnosc = 100 * poprawne / max(1, len(wzor), len(tekst))
    tempo = poprawne * 60 / max(1.0, sekundy)
    return celnosc, tempo


def diagnoza(wyniki):
    """Rekomendacja, nie certyfikat; najtrudniejsza próba ma znaczenie."""
    if len(wyniki) != len(PROBY):
        return "brak", 0, 0
    celnosc = sum(w[0] for w in wyniki)/len(wyniki)
    tempo = sum(w[1] for w in wyniki)/len(wyniki)
    poziom = "podstawowy"
    if min(w[0] for w in wyniki) >= 85 and celnosc >= 90 and tempo >= 60:
        poziom = "sredni"
    if min(w[0] for w in wyniki) >= 95 and tempo >= 140:
        poziom = "zaawansowany"
    return poziom, round(celnosc, 1), round(tempo, 1)


def kurs_dla(ust):
    rec = ust.get("reka")
    if rec in ("lewa", "prawa"):
        return rec
    wybrany = ust.get("kurs_edukacyjny")
    if wybrany in KURSY:
        return wybrany
    poziom, typ = ust.get("poziom_edukacyjny"), ust.get("typ_ucznia")
    if poziom == "podstawowy":
        return "palce"
    if typ == "dziecko":
        return "dziecko"
    if typ == "zaawansowany" or poziom == "zaawansowany":
        return "zaawansowany"
    if poziom == "sredni":
        return "dorosly"
    return "palce"


def cwiczenia(kurs):
    nazwa, pozycje = KURSY[kurs]
    instrukcja = ("Ćwicz bez pośpiechu, jedną ręką; przesuwaj dłoń "
                   "swobodnie po klawiaturze. Nie wymuszaj zasięgu."
                   if kurs in ("lewa", "prawa") else
                   "Pisz spokojnie, najpierw celność, potem tempo.")
    return [adapt.Cwiczenie("Kurs {}: {}".format(nazwa, t), tekst,
                            instrukcja) for t, tekst in pozycje]


def zaliczone_kursu(historia, kurs):
    wpisy = stat.poprawne_wpisy(historia)
    dl = {c.nazwa: len(c.tekst) for c in cwiczenia(kurs)}
    return {w["lekcja"] for w in wpisy if w["lekcja"] in dl
            and w["celnosc"] >= 95 and w["znaki"] >= dl[w["lekcja"]]}


def plan_kursu(historia, kurs):
    lista = cwiczenia(kurs)
    zal = zaliczone_kursu(historia, kurs)
    return [c for c in lista if c.nazwa not in zal] or lista


def trudne_pary(historia, lekcje, limit=3):
    """Wnioskuje pary z otoczenia trudnych znaków, bez zapisu naciśnięć."""
    historia = stat.migawka(historia)
    teksty = dict(lekcje)
    for kurs in KURSY:
        teksty.update((c.nazwa, c.tekst) for c in cwiczenia(kurs))
    trudne = dict(adapt.trudnosci(historia, teksty))
    wagi = Counter()
    for wpis in stat.poprawne_wpisy(historia)[-100:]:
        tekst = teksty.get(wpis["lekcja"], "")
        for i in range(len(tekst)-1):
            a, b = tekst[i:i+2]
            if a.isspace() or b.isspace() or not all(adapt.jak_wpisac(z) for z in (a, b)):
                continue
            waga = sum(trudne.get(z, 0)*wpis["bledy_znaki"].get(z, 0)
                       for z in set((a, b)))
            if waga:
                wagi[a+b] += waga
    return sorted(wagi, key=lambda p: (-wagi[p], p))[:limit]


def trening_par(historia, lekcje):
    return [adapt.Cwiczenie("Trudna para: " + p,
                           " ".join([p, p, p[::-1], p+p, p, p[::-1], p]),
                           "Powtórz spokojnie kombinację. " +
                           adapt.jak_wpisac(p[0]) + " " + adapt.jak_wpisac(p[1]))
            for p in trudne_pary(historia, lekcje)]


def plan_indywidualny(historia, lekcje, ustawienia):
    kurs = kurs_dla(ustawienia)
    powtorki = [] if kurs in ("lewa", "prawa") else trening_par(historia, lekcje)[:2]
    return powtorki + plan_kursu(historia, kurs)


def cele(historia, dzisiaj=None):
    """Czas w bieżącym tygodniu kalendarzowym i miesiącu."""
    dzis = dzisiaj or date.today()
    tydz, mies = dzis - timedelta(days=dzis.weekday()), dzis.replace(day=1)
    w = stat.poprawne_wpisy(historia, z_gra=True)
    czasy = []
    for od in (tydz, mies):
        czasy.append(sum(e["czas_s"] for e in w
                     if e["data"] and od <= e["data"].date() <= dzis))
    return tuple(czasy)


def opis_celow(historia, ustawienia, dzisiaj=None):
    czas_t, czas_m = cele(historia, dzisiaj)
    linie = []
    for nazwa, czas, klucz, domyslny in (
        ("Ten tydzień", czas_t, "cel_tygodniowy", 75),
        ("Ten miesiąc", czas_m, "cel_miesieczny", 300)):
        cel = ustawienia.get(klucz, domyslny)
        linie.append("{}: {} z {} min ({}%).".format(
            nazwa, stat.czas_po_polsku(czas), cel,
            min(100, round(czas / (cel * 60) * 100))))
    return "\n".join(linie)


def opis_ucznia(nazwa, historia, u, lekcje, dzisiaj=None):
    historia = stat.migawka(historia)
    kurs = kurs_dla(u)
    zdane = zaliczone_kursu(historia, kurs)
    poziom = dict(POZIOMY).get(u.get("poziom_edukacyjny"), "Jeszcze bez diagnozy")
    return "\n".join([
        "Profil: " + nazwa,
        "Poziom: " + poziom,
        "Kurs: {} ({} z {} zaliczonych).".format(
            KURSY[kurs][0], len(zdane), len(cwiczenia(kurs))),
        "Następne ćwiczenie: " + plan_kursu(historia, kurs)[0].nazwa,
        plan_nauki.opis_postepu(historia, lekcje, dzisiaj, u.get("cel_minut",15)),
        opis_celow(historia, u, dzisiaj),
        "Osiągnięcia:", osiagniecia.opis(historia),
    ])


# Wybór odpowiedzi zamiast przechwytywania globalnych skrótów NVDA i Windows.
QUIZ = {
    "Windows": (
        ("Otwórz Eksplorator plików", "Windows+E", "Windows+R", "Ctrl+E"),
        ("Otwórz ustawienia", "Windows+I", "Windows+U", "Ctrl+I"),
        ("Przełącz otwarte aplikacje", "Alt+Tab", "Ctrl+Tab", "Shift+Tab"),
        ("Otwórz okno Uruchamianie", "Windows+R", "Windows+F", "Alt+R")),
    "NVDA": (
        ("Odczytaj tytuł aktywnego okna", "NVDA+T", "NVDA+F7", "NVDA+S"),
        ("Odczytaj obiekt z fokusem", "NVDA+Tab", "NVDA+T", "NVDA+F12"),
        ("Lista elementów w trybie czytania", "NVDA+F7", "NVDA+F2", "NVDA+F5"),
        ("Przełącz tryb czytania i formularza", "NVDA+Spacja", "NVDA+Tab", "NVDA+T")),
    "Word": (
        ("Przejdź do początku dokumentu", "Ctrl+Home", "Ctrl+End", "Alt+Home"),
        ("Zapisz dokument", "Ctrl+S", "Ctrl+N", "Ctrl+O"),
        ("Wstaw podział strony", "Ctrl+Enter", "Shift+Enter", "Alt+Enter"),
        ("Cofnij ostatnią zmianę", "Ctrl+Z", "Ctrl+Y", "Ctrl+X")),
    "Excel": (
        ("Przejdź do komórki A1", "Ctrl+Home", "Ctrl+End", "Ctrl+P"),
        ("Zapisz skoroszyt", "Ctrl+S", "Ctrl+O", "Ctrl+N"),
        ("Znajdź w arkuszu", "Ctrl+F", "Ctrl+H", "Ctrl+G"),
        ("Przejdź na koniec obszaru danych", "Ctrl+End", "Ctrl+Home", "Alt+End")),
}


def losowy_quiz(temat, los=random):
    """Lista (pytanie, dobra odpowiedź, odpowiedzi), wszystko w losowej kolejności.

    Przy stałej kolejności wystarczyło zapamiętać miejsca na liście.
    """
    pytania = los.sample(QUIZ[temat], len(QUIZ[temat]))
    return [(pytanie, dobra, los.sample((dobra, *inne), len(inne) + 1))
            for pytanie, dobra, *inne in pytania]


def importuj_kurs(sciezka, docelowy, zajete=()):
    """Import całego pliku naraz. Nie usuwamy istniejących własnych lekcji."""
    from pathlib import Path
    import moje_lekcje
    try:
        with Path(sciezka).open("rb") as f:
            dane = f.read(1024*1024+1)
        if len(dane) > 1024*1024:
            raise ValueError("Plik przekracza 1 MB.")
        try:
            tekst = dane.decode("utf-8-sig")
        except UnicodeDecodeError:
            tekst = dane.decode("cp1250")
        stare = moje_lekcje.wczytaj(docelowy)
        nazwy = list(zajete) + [n for n,_ in stare]
        nowe = []
        for numer, linia in enumerate(tekst.splitlines(), 1):
            if not linia.strip():
                continue
            n, kreska, t = linia.partition("|")
            if not kreska or len(nowe) >= 200:
                raise ValueError("Niepoprawny format lub limit 200 lekcji, linia {}.".format(numer))
            n, t, zmiana = moje_lekcje.przygotuj(n, t)
            blad = moje_lekcje.blad(n,t,nazwy)
            if blad:
                raise ValueError("Linia {}: {}".format(numer, blad))
            if zmiana:
                raise ValueError("Linia {}: znaki spoza klawiatury; popraw plik.".format(numer))
            nowe.append((n,t))
            nazwy.append(n)
        if not nowe:
            raise ValueError("Plik nie zawiera lekcji.")
        if not moje_lekcje._zapisz_plik(docelowy, stare + nowe):
            raise ValueError("Nie udało się zapisać kursu.")
        return nowe, "Zaimportowano {} lekcji.".format(len(nowe))
    except (OSError, ValueError, UnicodeError, moje_lekcje.BladPliku) as blad:
        return [], "Import przerwany. " + str(blad)
