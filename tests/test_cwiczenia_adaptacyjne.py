import string

import cwiczenia_adaptacyjne as c


def wpis(bledy, lekcja="L"):
    return {"data": "2026-12-21T22:00:00", "lekcja": lekcja, "celnosc": 90,
            "znaki_na_minute": 60, "bledy_znaki": bledy}


def test_jak_wpisac():
    assert c.jak_wpisac("f") == "F: lewy wskazujący palec, rząd podstawowy."
    assert c.jak_wpisac("ż") == (
        "Z z kropką: prawy Alt i klawisz z, lewy mały palec, rząd dolny.")
    assert c.jak_wpisac("ź").startswith("Z z kreską: prawy Alt i klawisz x")
    assert "prawy Shift" in c.jak_wpisac("A")
    assert "lewy Shift" in c.jak_wpisac("J")
    assert "prawy Alt oraz prawy Shift" in c.jak_wpisac("Ż")
    assert "lewy Shift i klawisz minus" in c.jak_wpisac("_")
    assert c.jak_wpisac(" ") == "Spacja: kciuk."
    for zly in ("", "ab", "漢", None):
        assert c.jak_wpisac(zly) == ""


def test_kazdy_znak_klawiatury_i_lekcji_ma_opis():
    from lekcje import LEKCJE
    znaki = set(string.ascii_letters + string.digits + string.punctuation
                + "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ ")
    for _, tekst in LEKCJE:
        znaki |= set(tekst)
    assert [z for z in sorted(znaki) if not c.jak_wpisac(z)] == []


def test_swieze_bledy_waza_wiecej():
    historia = [wpis({"a": 2})] + [wpis({}) for _ in range(5)]
    historia.append(wpis({"b": 2}))
    assert [z for z, _ in c.trudnosci(historia)] == ["b", "a"]


def test_bezbledne_przepisanie_zdejmuje_znak():
    historia = [wpis({"a": 2})] + [wpis({}, "z a") for _ in range(3)]
    assert c.trudnosci(historia, {"z a": "ala"}) == []
    assert c.trudnosci(historia)[0][0] == "a"
    assert c.trudnosci(historia, {"z a": "bbb"})[0][0] == "a"


def test_stare_bledy_w_koncu_znikaja():
    historia = [wpis({"a": 1})] + [wpis({}) for _ in range(20)]
    assert c.trudnosci(historia) == []
    assert c.trudnosci([]) == []
    assert c.trudnosci([None, 5]) == []


def test_podobny_znak():
    assert c.podobny_znak("ż") == "z"
    assert c.podobny_znak("A") == "a"
    assert c.podobny_znak("f") == "g"
    assert c.podobny_znak("l") == ";"
    assert c.podobny_znak("p") == "o"
    assert c.podobny_znak(" ") == ""


def test_plan_cwiczy_wybrane_znaki():
    plan = c.plan_cwiczen([("ż", 5), ("A", 3), (",", 1), ("q", 1)], ziarno=1)
    assert plan == c.plan_cwiczen(
        [("ż", 5), ("A", 3), (",", 1), ("q", 1)], ziarno=1)
    assert [p.nazwa for p in plan] == [
        "Rozgrzewka: z z kropką", "Porównanie: z z kropką i z",
        "Rozgrzewka: duże a", "Porównanie: duże a i a",
        "Rozgrzewka: przecinek", "Porównanie: przecinek i kropka",
        "Słowa z trudnymi znakami"]
    for cwiczenie in plan:
        assert 0 < len(cwiczenie.tekst) <= 70
        assert cwiczenie.tekst == " ".join(cwiczenie.tekst.split())
        assert cwiczenie.instrukcja
    assert "ż" in plan[0].tekst and "ż" in plan[-1].tekst
    assert "q" not in plan[-1].instrukcja


def test_plan_dla_kazdego_znaku_zawiera_ten_znak():
    for znak in string.ascii_letters + string.digits + string.punctuation \
            + "ąćęłńóśźż ":
        plan = c.plan_cwiczen([(znak, 1)], ziarno=0)
        assert plan and znak in plan[0].tekst, repr(znak)


def test_plan_bez_danych():
    assert c.plan_cwiczen([]) == []
    assert c.plan_cwiczen(None) == []
    assert c.plan_cwiczen([("漢", 9), ("a", 0)]) == []
    assert c.plan_cwiczen([("a", 1)], maks_znakow=0) == []
    assert c.opis_planu([]).startswith("Najpierw ukończ")
    assert c.opis_planu(c.plan_cwiczen([("f", 1)])).startswith(
        "Liczba ćwiczeń: 3. Pierwsze: Rozgrzewka: f. F: lewy")


def test_porownanie_mowi_wspolny_palec_raz():
    assert c._jak_oba("h", "j") == (
        "H i J: prawy wskazujący palec, rząd podstawowy.")
    assert c._jak_oba("j", "k") == c.jak_wpisac("j") + " " + c.jak_wpisac("k")
    assert c._jak_oba("a", " ") == c.jak_wpisac("a") + " Spacja: kciuk."
    assert c._jak_oba("ą", "a") == c.jak_wpisac("ą") + " " + c.jak_wpisac("a")
