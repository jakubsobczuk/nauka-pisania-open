"""Podręcznik otwierany z programu jako strona w przeglądarce.

Po stronie NVDA chodzi nagłówkami (klawisz H), a w polu tekstowym by nie mógł.
Strona powstaje z PODRECZNIK.md: w exe leży on w środku pliku programu,
a przy pracy z kodem obok niego. Bez wx.
"""

import html
import os
import re
import sys
from pathlib import Path

STRONA = """<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width">
<meta name="color-scheme" content="light dark">
<title>{}</title>
<style>
body {{ font: 1.25rem/1.6 sans-serif; max-width: 40em; margin: 1em auto; padding: 0 1em; }}
</style>
</head>
<body>
{}
</body>
</html>
"""


def _w_linii(tekst):
    """Pogrubienie i `kod`; reszta znaków jest zabezpieczona."""
    tekst = html.escape(tekst, quote=False)
    tekst = re.sub(r"`([^`]+)`", r"<code>\1</code>", tekst)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", tekst)


def na_html(tekst):
    """Zamienia prosty Markdown podręcznika na stronę HTML.

    Zna nagłówki, akapity, listy (- i 1.) oraz przykłady wcięte
    co najmniej czterema spacjami. Więcej podręcznik nie używa.
    """
    wynik, lista, tytul = [], None, ""

    def zamknij_liste():
        nonlocal lista
        if lista:
            wynik.append("</li>\n</{}>".format(lista))
            lista = None

    for linia in tekst.splitlines():
        if not linia.strip():
            continue
        naglowek = re.match(r"(#{1,6}) (.+)", linia)
        punkt = re.match(r"(-|\d+\.) (.+)", linia)
        if naglowek:
            zamknij_liste()
            poziom, tresc = len(naglowek[1]), naglowek[2].strip()
            tytul = tytul or tresc
            wynik.append("<h{0}>{1}</h{0}>".format(poziom, _w_linii(tresc)))
        elif punkt:
            rodzaj = "ul" if punkt[1] == "-" else "ol"
            if lista == rodzaj:
                wynik.append("</li>")
            else:
                zamknij_liste()
                wynik.append("<{}>".format(rodzaj))
                lista = rodzaj
            wynik.append("<li>" + _w_linii(punkt[2]))
        elif linia.startswith("    "):
            wynik.append("<pre>{}</pre>".format(
                html.escape(linia.strip(), quote=False)))
        else:
            zamknij_liste()
            wynik.append("<p>{}</p>".format(_w_linii(linia.strip())))
    zamknij_liste()
    return STRONA.format(html.escape(tytul), "\n".join(wynik))


def otworz(katalog, uruchom=None):
    """Zapisuje PODRECZNIK.html w folderze danych, otwiera go i zwraca komunikat.

    `uruchom` to funkcja otwierająca plik, w testach podstawiona.
    """
    zrodlo = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1])) / "PODRECZNIK.md"
    cel = Path(katalog) / "PODRECZNIK.html"
    try:
        strona = na_html(zrodlo.read_text(encoding="utf-8-sig")).encode("utf-8")
        # Plik z paczki leży często w tym samym miejscu i jest taki sam.
        if not cel.is_file() or cel.read_bytes() != strona:
            cel.write_bytes(strona)
        (uruchom or os.startfile)(str(cel))
    except OSError:
        return ("Nie udało się otworzyć podręcznika. "
                "Skróty i opis trybów są pod F1.")
    return ("Otwieram podręcznik w przeglądarce. "
            "Klawisz H przechodzi po nagłówkach.")
