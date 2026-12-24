"""Logika dyktanda: krótkie fragmenty, powtórki, porównanie słowami.

Czysta logika bez wx. Okno dyktuje jeden fragment, użytkownik pisze go
i zatwierdza Enterem, potem przychodzi następny.
"""

import difflib
import unicodedata

import czytanie
import statystyki as zestawienia
import wymowa

_KONCE_ZDAN = ".!?…"


def podziel_na_fragmenty(tekst, maks_slow=3, maks_znakow=30):
    """Dzieli tekst na kawałki do zapamiętania ze słuchu.

    Fragment kończy się na końcu zdania, na "|" (ten znak nie wchodzi do
    fragmentu) albo gdy przekroczyłby limit słów lub znaków. Słowa nie są
    cięte, więc jedno bardzo długie słowo tworzy własny fragment.
    """
    fragmenty = []
    for czesc in (tekst or "").split("|"):
        biezacy = []
        for slowo in czesc.split():
            if biezacy and (len(biezacy) >= maks_slow
                            or len(" ".join(biezacy + [slowo])) > maks_znakow):
                fragmenty.append(" ".join(biezacy))
                biezacy = []
            biezacy.append(slowo)
            if slowo[-1] in _KONCE_ZDAN:
                fragmenty.append(" ".join(biezacy))
                biezacy = []
        if biezacy:
            fragmenty.append(" ".join(biezacy))
    return fragmenty


def _slowa(tekst, ignoruj_wielkosc, ignoruj_interpunkcje):
    """Pary (słowo do porównania, słowo do pokazania)."""
    wynik = []
    # NFC, żeby "ż" wklejone jako dwa znaki nie było uznane za błąd.
    for slowo in unicodedata.normalize("NFC", tekst or "").split():
        klucz = slowo
        if ignoruj_interpunkcje:
            klucz = "".join(z for z in klucz if z.isalnum())
        if ignoruj_wielkosc:
            klucz = klucz.casefold()
        if klucz:
            wynik.append((klucz, slowo))
    return wynik


def porownaj(wpisane, wzorzec, ignoruj_wielkosc=False,
             ignoruj_interpunkcje=False):
    """Porównuje słowami, więc pominięte słowo nie psuje reszty.

    Zwraca słownik: zgodne, slowa (większa z liczb słów), celnosc w %
    i roznice jako listę par (oczekiwane, wpisane).
    """
    wz = _slowa(wzorzec, ignoruj_wielkosc, ignoruj_interpunkcje)
    wp = _slowa(wpisane, ignoruj_wielkosc, ignoruj_interpunkcje)
    dopasowanie = difflib.SequenceMatcher(
        None, [k for k, _ in wz], [k for k, _ in wp], autojunk=False)
    zgodne, roznice = 0, []
    for rodzaj, a1, a2, b1, b2 in dopasowanie.get_opcodes():
        if rodzaj == "equal":
            zgodne += a2 - a1
            continue
        for i in range(max(a2 - a1, b2 - b1)):
            roznice.append((wz[a1 + i][1] if a1 + i < a2 else "",
                            wp[b1 + i][1] if b1 + i < b2 else ""))
    slowa = max(len(wz), len(wp))
    celnosc = round(100.0 * zgodne / slowa, 1) if slowa else 0.0
    return {"zgodne": zgodne, "slowa": slowa, "celnosc": celnosc,
            "roznice": roznice}


def bledy_znakow(oczekiwane, wpisane):
    """Słownik {znak wzorca: ile razy zastąpiony lub pominięty}."""
    bledy = {}
    dopasowanie = difflib.SequenceMatcher(None, oczekiwane, wpisane,
                                          autojunk=False)
    for rodzaj, a1, a2, _b1, _b2 in dopasowanie.get_opcodes():
        if rodzaj in ("replace", "delete"):
            for znak in oczekiwane[a1:a2]:
                bledy[znak] = bledy.get(znak, 0) + 1
    return bledy


def opis_roznicy(oczekiwane, wpisane):
    """Opis jednej różnicy, który da się zrozumieć ze słuchu.

    Słowa brzmiące tak samo (może, morze) różnią się tu nazwanymi znakami.
    Zbitki typu "ddd" są czytane po literach.
    """
    # Gdy jedno słowo z pary jest zbitką, literujemy oba, żeby dało się
    # je porównać ze słuchu.
    literami = any(s and czytanie.zbitka(s) for s in (oczekiwane, wpisane))

    def slowo(tekst):
        if not literami:
            return tekst
        return " ".join(wymowa.nazwa_znaku(z) for z in tekst)

    if not wpisane:
        return "Pominięte słowo: {}.".format(slowo(oczekiwane))
    if not oczekiwane:
        return "Dodatkowe słowo: {}.".format(slowo(wpisane))
    for i, (a, b) in enumerate(zip(oczekiwane, wpisane)):
        if a != b:
            szczegol = "znak {}: miało być {}, jest {}".format(
                i + 1, wymowa.nazwa_znaku(a), wymowa.nazwa_znaku(b))
            break
    else:
        i = min(len(oczekiwane), len(wpisane))
        if len(oczekiwane) > len(wpisane):
            szczegol = "brakuje: " + ", ".join(
                wymowa.nazwa_znaku(z) for z in oczekiwane[i:])
        else:
            szczegol = "za dużo: " + ", ".join(
                wymowa.nazwa_znaku(z) for z in wpisane[i:])
    return "Słowo {}, wpisano {}, {}.".format(
        slowo(oczekiwane), slowo(wpisane), szczegol)


class Dyktando:
    """Stan jednego dyktanda."""

    def __init__(self, tekst, ignoruj_wielkosc=False,
                 ignoruj_interpunkcje=False, maks_slow=3):
        self.fragmenty = podziel_na_fragmenty(tekst, maks_slow)
        self.ignoruj_wielkosc = ignoruj_wielkosc
        self.ignoruj_interpunkcje = ignoruj_interpunkcje
        self.odpowiedzi = []
        self.powtorki = 0

    @property
    def numer(self):
        """Numer bieżącego fragmentu od 1; po końcu równy liczbie fragmentów."""
        return min(len(self.odpowiedzi) + 1, len(self.fragmenty))

    @property
    def skonczone(self):
        return len(self.odpowiedzi) >= len(self.fragmenty)

    def fragment(self):
        """Bieżący fragment albo "" po końcu."""
        return "" if self.skonczone else self.fragmenty[len(self.odpowiedzi)]

    def do_mowy(self):
        """Fragment z nazwaną interpunkcją i wielkimi literami.

        Długie ciągi cyfr są rozdzielane, żeby nie były czytane jako
        jedna wielka liczba.
        """
        slowa = [" ".join(s) if s.isdigit() and len(s) > 4 else s
                 for s in self.fragment().split()]
        return wymowa.opisz_tekst(" ".join(slowa))

    def powtorz(self):
        """Jak do_mowy, ale liczy powtórkę."""
        if not self.skonczone:
            self.powtorki += 1
        return self.do_mowy()

    def literuj(self):
        """Fragment znak po znaku."""
        return ", ".join(wymowa.nazwa_znaku(z) for z in self.fragment())

    def odpowiedz(self, wpisane):
        """Przyjmuje odpowiedź na bieżący fragment i przechodzi dalej.

        Pusta odpowiedź albo koniec dyktanda zwraca None i nic nie zmienia.
        """
        if self.skonczone or not (wpisane or "").strip():
            return None
        wynik = porownaj(wpisane, self.fragment(), self.ignoruj_wielkosc,
                         self.ignoruj_interpunkcje)
        self.odpowiedzi.append((self.fragment(), wpisane, wynik))
        return wynik

    def wynik(self):
        """Suma po zatwierdzonych fragmentach."""
        zgodne = sum(w["zgodne"] for _, _, w in self.odpowiedzi)
        slowa = sum(w["slowa"] for _, _, w in self.odpowiedzi)
        return {
            "zgodne": zgodne,
            "slowa": slowa,
            "celnosc": round(100.0 * zgodne / slowa, 1) if slowa else 0.0,
            "roznice": [r for _, _, w in self.odpowiedzi for r in w["roznice"]],
        }

    def opis_wyniku(self, maks_roznic=5):
        """Wynik w krótkich zdaniach, po jednym w linii."""
        dane = self.wynik()
        linie = ["Dyktando: dobrze {} z {} {}, celność {}%.".format(
            dane["zgodne"], dane["slowa"],
            zestawienia.odmien(dane["slowa"], "słowa", "słów", "słów"),
            zestawienia.liczba(dane["celnosc"]))]
        for oczekiwane, wpisane in dane["roznice"][:maks_roznic]:
            linie.append(opis_roznicy(oczekiwane, wpisane))
        reszta = len(dane["roznice"]) - maks_roznic
        if reszta > 0:
            linie.append("Pozostałych różnic: {}.".format(reszta))
        return "\n".join(linie)

    def wpis_historii(self, nazwa_lekcji, czas_s):
        """Słownik do logika.zapisz_wynik_sesji, z polem tryb "dyktando".

        Prędkość liczona jest z wpisanych znaków. Zapisuje błędy per znak.
        """
        znaki = sum(len(wpisane) for _, wpisane, _ in self.odpowiedzi)
        bledy_znaki = {}
        for wzorzec, wpisane, _ in self.odpowiedzi:
            a = unicodedata.normalize("NFC", wzorzec)
            b = unicodedata.normalize("NFC", wpisane.strip())
            if self.ignoruj_wielkosc:
                a, b = a.casefold(), b.casefold()
            for znak, ile in bledy_znakow(a, b).items():
                if self.ignoruj_interpunkcje and not znak.isalnum() \
                        and not znak.isspace():
                    continue
                bledy_znaki[znak] = bledy_znaki.get(znak, 0) + ile
        return {
            "lekcja": nazwa_lekcji,
            "tryb": "dyktando",
            "czas_s": round(max(czas_s, 0), 1),
            "znaki": znaki,
            "bledy": sum(bledy_znaki.values()),
            "bledy_znaki": bledy_znaki,
            "celnosc": self.wynik()["celnosc"],
            "znaki_na_minute": round(znaki / czas_s * 60, 1)
            if czas_s >= 1 else 0.0,
        }
