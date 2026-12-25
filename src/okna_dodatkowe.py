"""Część głównego okna: wygląd i metody otwierające inne okna.

Klasa jest dołączana do GlowneOkno w okno.py i korzysta z jego pól.
"""

import aktualizacje_okno
import dyktando_okno
import dzwieki
import edukacja
import edukacja_okno
import gra_klawisze_okno
import profile_ucznia
import klawiatura_okno
import kopia_okienka
import logika
import moje_lekcje
import moje_lekcje_okno
import motyw
import numeryczna_okno
import pierwsze_kroki
import pierwsze_kroki_okno
import plan_nauki
import plan_okno
import start_okno
import po_kawalku_okno
import pomoc_okno
import raport_okno
import skroty_trening_okno
import spis_lekcji_okno
import tekst_z_pliku_okno
import ustawienia as ust
import ustawienia_okno
import wx
from lekcje import LEKCJE, nazwy_lekcji, LEKCJE_PROGRAMU, dolacz_wlasne, dzial
from menu import ID_MNIEJSZE, ID_MOTYWY, ID_WIEKSZE, ID_WIZUALNA_KLAWIATURA


class OknaDodatkowe:
    """Wygląd i inne okna."""

    def sprawdz_aktualizacje(self, event=None):
        self.cwiczenie.zatrzymaj()
        try:
            with aktualizacje_okno.OknoAktualizacji(self) as dialog:
                dialog.ShowModal()
        finally:
            self.cwiczenie.wznow()
            self.wejscie.SetFocus()

    def zastosuj_wyglad(self):
        u, _ = ust.wczytaj(logika.sciezka_ustawien())
        self.klawiatura_widok.Show(u["wizualna_klawiatura"])
        self.wskazowka_klawisza.Show(u["wizualna_klawiatura"])
        self.GetMenuBar().Check(ID_WIZUALNA_KLAWIATURA, u["wizualna_klawiatura"])
        motyw.zastosuj(self, u["motyw"], u["skala"])
        klucze = [klucz for klucz, _ in motyw.NAZWY]
        self.GetMenuBar().Check(ID_MOTYWY + klucze.index(u["motyw"]), True)

    def pokaz_start(self, event=None, start_programu=False):
        """Ekran startowy nie zmienia ćwiczenia do chwili wyboru akcji."""
        u = logika.wczytaj_ustawienia()
        if start_programu and not u["ekran_startowy"]:
            self.zaproponuj_pierwsze_kroki()
            return
        historia = logika.wczytaj_historie()
        opis, procent = start_okno.dane_startu(
            historia, LEKCJE, self.wybor.GetStringSelection(), ust.cel_minut(u))
        profil = self._profile_uczniow()
        opis = "Profil: " + profil.nazwy[profil.aktywny] + "\n" + opis
        self.cwiczenie.zatrzymaj()
        try:
            with start_okno.OknoNawigacji(
                    self, "Nauka pisania", start_okno.OPCJE_STARTU,
                    self.wyglad(), opis, procent) as okno:
                okno.ShowModal()
                wybor = okno.wybrana
        finally:
            self.cwiczenie.wznow()
        self.wejscie.SetFocus()
        if wybor == "od_poczatku":
            self.wczytaj_lekcje(0)
            self.zaproponuj_pierwsze_kroki()
        elif wybor == "kontynuuj":
            if start_programu and pierwsze_kroki.czy_zapytac(u, historia):
                self.zaproponuj_pierwsze_kroki()
            else:
                self.powtorz_komunikat()
        elif wybor is not None:
            akcje = {
                "lekcje": self.znajdz_lekcje,
                "plan": self.co_dalej,
                "edukacja": self.centrum_nauki,
                "proba": self.start_tryb_czasowy,
                "cwiczenia": self.pokaz_cwiczenia,
                "postepy": self.raport,
                "ustawienia": self.otworz_ustawienia,
                "pomoc": self.pomoc,
            }
            akcje[wybor]()

    def pokaz_cwiczenia(self, event=None):
        """Drugie menu z ćwiczeniami; Escape zachowuje bieżącą lekcję."""
        with start_okno.OknoNawigacji(
                self, "Ćwiczenia i gry", start_okno.OPCJE_CWICZEN,
                self.wyglad()) as okno:
            okno.ShowModal()
            wybor = okno.wybrana
        self.wejscie.SetFocus()
        if wybor is not None:
            akcje = {
                "klawiatura": self.poznaj_klawiature,
                "pierwsze_kroki": self.pierwsze_kroki,
                "gra": self.zlap_klawisz,
                "dyktando": self.start_dyktando,
                "dyktando_poziomy": self.dyktando_z_poziomami,
                "znaki": self.cwicz_po_znaku,
                "slowa": self.cwicz_po_slowie,
                "trening": self.trening,
                "skroty": self.trening_skrotow,
                "numeryczna": self.klawiatura_numeryczna,
            }
            akcje[wybor]()

    def przelacz_klawiature(self, event=None):
        u = logika.wczytaj_ustawienia()
        pokaz = not u["wizualna_klawiatura"]
        self._zmien_wyglad("Klawiatura na ekranie włączona." if pokaz
                           else "Klawiatura na ekranie wyłączona.",
                           wizualna_klawiatura=pokaz)
        self.wejscie.SetFocus()

    def _zmien_wyglad(self, komunikat, **zmiany):
        """Zapisuje ustawienie i mówi, co się zmieniło albo czemu się nie udało."""
        _, problemy = ust.zmien(logika.sciezka_ustawien(), **zmiany)
        self.zastosuj_wyglad()
        self.komunikat(" ".join(problemy) or komunikat, mow=True)

    def przelacz_pelny_ekran(self, event=None):
        """Pełny ekran zachowuje menu i wszystkie skróty klawiaturowe."""
        wlacz = not self.IsFullScreen()
        if self.IsShown():
            self.ShowFullScreen(wlacz, wx.FULLSCREEN_NOBORDER | wx.FULLSCREEN_NOCAPTION)
        self.komunikat("Tryb pełnoekranowy." if wlacz
                       else "Zwykły widok okna.", mow=True)
        self.wejscie.SetFocus()

    def wyglad(self):
        """Para (motyw, skala) dla dodatkowych okien."""
        u, _ = ust.wczytaj(logika.sciezka_ustawien())
        return u["motyw"], u["skala"]

    def zmien_czcionke(self, event):
        krok = {ID_WIEKSZE: 1, ID_MNIEJSZE: -1}.get(event.GetId())
        u, _ = ust.wczytaj(logika.sciezka_ustawien())
        skala = motyw.zmien_skale(u["skala"], krok) if krok else 100
        self._zmien_wyglad("Czcionka {} procent.".format(skala), skala=skala)

    def zmien_motyw(self, event):
        klucz, nazwa = motyw.NAZWY[event.GetId() - ID_MOTYWY]
        self._zmien_wyglad("Kolory: {}.".format(nazwa), motyw=klucz)

    def dyktando_z_poziomami(self, event=None):
        """Ctrl+Shift+Y: dyktando w krótkich częściach, w osobnym oknie."""
        with dyktando_okno.OknoDyktanda(
                self, self.tylko_glosem, logika.wczytaj_historie,
                logika.zapisz_wynik_sesji,
                ignoruj_wielkosc=self.ignoruj_check.GetValue(),
                wyglad=self.wyglad(), uzyte=self.uzyte_dyktanda) as okno:
            okno.ShowModal()
        self.wejscie.SetFocus()

    def poznaj_klawiature(self, event=None):
        """Ctrl+K: nazwy klawiszy i gra w szukanie klawisza."""
        with klawiatura_okno.OknoKlawiatury(self, self.wypowiedz,
                                            wyglad=self.wyglad()) as okno:
            okno.ShowModal()
        self.wejscie.SetFocus()

    def co_dalej(self, event=None):
        """Ctrl+P: plan na dziś ułożony z historii wyników."""
        historia = logika.wczytaj_historie()
        kroki = plan_nauki.plan(historia, LEKCJE)
        opis = plan_nauki.opis_postepu(historia, LEKCJE, cel_minut=ust.cel_minut(
            logika.wczytaj_ustawienia()))
        poziom = dzial(kroki[-1].lekcja)[0]
        opis += "\n" + plan_nauki.postep_poziomow(historia, LEKCJE, dzial)[poziom]
        with plan_okno.OknoPlanu(self, kroki, opis, wyglad=self.wyglad()) as okno:
            okno.ShowModal()
            krok = okno.wybrany
        if krok is None:
            self.wejscie.SetFocus()
        elif krok.rodzaj == "trening":
            self.trening()
        else:
            self.wczytaj_lekcje(nazwy_lekcji().index(krok.lekcja))

    def sciezka_moich_lekcji(self):
        """Plik własnych lekcji w katalogu danych."""
        return logika.sciezka_ustawien().with_name(moje_lekcje.NAZWA_PLIKU)

    def edytuj_lekcje(self, event=None):
        """Ctrl+L: dodawanie, poprawianie i usuwanie własnych lekcji."""
        with moje_lekcje_okno.OknoMoichLekcji(
                self, self.wypowiedz, self.sciezka_moich_lekcji(),
                zajete=[nazwa for nazwa, _ in LEKCJE_PROGRAMU],
                wyglad=self.wyglad()) as okno:
            okno.ShowModal()
            zmieniono = okno.zmieniono
        if zmieniono:
            self.odswiez_lekcje()
        self.wejscie.SetFocus()

    def odswiez_lekcje(self):
        """Nowa lista lekcji; ćwiczenie trwa, jeśli jego lekcja się nie zmieniła."""
        biezaca = LEKCJE[self.wybor.GetSelection()]
        dolacz_wlasne(self.sciezka_moich_lekcji())
        self.wybor.Set(nazwy_lekcji())
        if biezaca in LEKCJE:
            self.wybor.SetSelection(LEKCJE.index(biezaca))
            self.komunikat("Lista lekcji odświeżona. Własne lekcje są na jej końcu.",
                           mow=True)
        else:  # lekcja usunięta albo poprawiona
            nazwy = nazwy_lekcji()
            self.wczytaj_lekcje(
                nazwy.index(biezaca[0]) if biezaca[0] in nazwy else 0)

    def tekst_z_pliku(self, event=None):
        """Ctrl+Shift+U: przepisywanie pliku po fragmencie, z zakładką."""
        sesja = tekst_z_pliku_okno.wybierz_fragment(
            self, logika.sciezka_ustawien().parent, wyglad=self.wyglad())
        if sesja is None:
            self.wejscie.SetFocus()
        else:
            self.zacznij_fragment(sesja)

    def raport(self, event=None):
        """Ctrl+Shift+B: okno z pełnym raportem postępów."""
        historia = logika.wczytaj_historie()
        poziomy = plan_nauki.postep_poziomow(historia, LEKCJE, dzial)
        with raport_okno.OknoRaportu(self, historia, wyglad=self.wyglad(),
                                     poziomy="\n".join(poziomy.values())) as okno:
            okno.ShowModal()
        self.wejscie.SetFocus()

    def zapisz_wyniki(self, event=None):
        """Ctrl+Shift+E: zapis historii do pliku CSV albo TXT."""
        komunikat = raport_okno.eksportuj(self, logika.wczytaj_historie())
        if komunikat:
            self.komunikat(komunikat)  # bez mowy: NVDA czytał już okienko
        self.wejscie.SetFocus()

    def zapisz_kopie(self, event=None):
        """Ctrl+Shift+K: wyniki, ustawienia i własne lekcje w jednym pliku."""
        kopia_okienka.zapisz_kopie(self, logika.sciezka_ustawien().parent)
        self.wejscie.SetFocus()

    def wczytaj_kopie(self, event=None):
        """Ctrl+Shift+O: zastępuje postępy tymi z kopii, po pytaniu."""
        if kopia_okienka.wczytaj_kopie(self, logika.sciezka_ustawien().parent):
            ustawienia = logika.wczytaj_ustawienia()
            self.mowa = ustawienia["mowa"]
            self.oglaszanie = ustawienia["oglaszanie"]
            self.mowca.odswiez()
            self.ignoruj_check.SetValue(ustawienia["ignoruj_wielkosc"])
            self.zastosuj_wyglad()
            self.odswiez_lekcje()
            self.komunikat("Postępy z kopii są już w programie.", mow=True)
        self.wejscie.SetFocus()

    def pomoc(self, event=None):
        """F1: skróty i opis trybów."""
        with pomoc_okno.OknoPomocy(self, self.GetMenuBar(),
                                   wyglad=self.wyglad()) as okno:
            okno.ShowModal()
        self.wejscie.SetFocus()

    def pierwsze_kroki(self, event=None):
        """Shift+F1: gdzie położyć palce, krok po kroku."""
        with pierwsze_kroki_okno.OknoPierwszychKrokow(
                self, self.wypowiedz, wyglad=self.wyglad()) as okno:
            okno.ShowModal()
        self.wejscie.SetFocus()

    def zaproponuj_pierwsze_kroki(self):
        """Pyta nową osobę, tylko raz, czy pokazać pierwsze kroki."""
        ustawienia = logika.wczytaj_ustawienia()
        if not pierwsze_kroki.czy_zapytac(ustawienia, logika.wczytaj_historie()):
            return
        ustawienia["pierwsze_kroki"] = True
        logika.zapisz_ustawienia(ustawienia)
        with wx.MessageDialog(
                self, "Czy pokazać, gdzie położyć palce? Potrwa to chwilę. "
                "Później otworzysz to skrótem Shift+F1.", "Pierwsze kroki",
                wx.YES_NO | wx.CANCEL | wx.ICON_QUESTION) as pytanie:
            chce = pytanie.ShowModal() == wx.ID_YES
        if chce:
            self.pierwsze_kroki()
        self.powtorz_komunikat()  # przypomina, jaka lekcja czeka

    def cwicz_po_slowie(self, event=None):
        """F7: program mówi jedno słowo naraz."""
        self._cwicz_po_kawalku("slowo")

    def cwicz_po_znaku(self, event=None):
        """F8: program mówi jeden znak naraz."""
        self._cwicz_po_kawalku("znak")

    def _cwicz_po_kawalku(self, tryb):
        """Bierze tekst z bieżącego ćwiczenia, nic nie zapisuje do wyników."""
        if self.aktualny_wzor.strip():
            with po_kawalku_okno.OknoPoKawalku(
                    self, self.aktualny_wzor, self.wypowiedz, tryb=tryb,
                    wyglad=self.wyglad(), dzwieki=dzwieki) as okno:
                okno.ShowModal()
        self.wejscie.SetFocus()

    def otworz_ustawienia(self, event=None):
        """Ctrl+,: okno Ustawień (modalne); focus wraca do pola wpisywania."""
        with ustawienia_okno.UstawieniaOkno(self, self.zastosuj_ustawienia) as dialog:
            dialog.ShowModal()
        self.wejscie.SetFocus()

    def zastosuj_ustawienia(self, dialog):
        """Wołane po zapisie w oknie Ustawień; zmiany działają od razu."""
        ustawienia = dialog.odczytaj()
        self.mowa = ustawienia["mowa"]
        self.oglaszanie = ustawienia["oglaszanie"]
        self.mowca.odswiez()
        self.zastosuj_wyglad()
        self.ignoruj_check.SetValue(ustawienia["ignoruj_wielkosc"])
        przed = self.cwiczenie.ukonczone
        if self.wejscie.GetValue():
            self.sprawdz()
        if self.cwiczenie.ukonczone == przed:  # wynik lekcji jest ważniejszy
            self.komunikat(" ".join(dialog.problemy) or "Ustawienia zapisane.",
                           mow=True)

    def _profile_uczniow(self):
        return getattr(self, "profile_uczniow", None) or profile_ucznia.Profile(
            logika._katalog_baza())

    def _start_kurs_edukacyjny(self, plan):
        if not plan:
            self.komunikat("Brak trudnych kombinacji. Ukończ kilka lekcji, "
                           "aby program dobrał powtórki.", mow=True)
            return
        self.wczytaj_lekcje(self.wybor.GetSelection(), przenies_fokus=False)
        self.plan = list(plan)
        self.teksty_treningu.update((x.nazwa, x.tekst) for x in plan)
        self.start_cwiczenia("Ćwiczeń w planie: {}. ".format(len(plan)))

    def centrum_nauki(self, event=None):
        """Centrum edukacyjne na natywnych kontrolkach Windows."""
        profile = self._profile_uczniow()
        historia = logika.wczytaj_historie()
        u = logika.wczytaj_ustawienia()
        opis = edukacja.opis_ucznia(profile.nazwy[profile.aktywny], historia, u, LEKCJE)
        dni = plan_nauki.sekundy_dzisiaj(historia)
        procent = min(100, round(100 * dni / (ust.cel_minut(u) * 60)))
        self.cwiczenie.zatrzymaj()
        try:
            with start_okno.OknoNawigacji(
                    self, "Centrum nauki", edukacja_okno.OPCJE, self.wyglad(),
                    opis, procent) as okno:
                okno.ShowModal()
                wybor = okno.wybrana
        finally:
            self.cwiczenie.wznow()
        self.wejscie.SetFocus()
        if wybor == "kurs":
            self._start_kurs_edukacyjny(edukacja.plan_indywidualny(historia, LEKCJE, u))
        elif wybor == "pary":
            self._start_kurs_edukacyjny(edukacja.trening_par(historia, LEKCJE))
        elif wybor == "profil":
            self.wybierz_profil_ucznia(profile)
        elif wybor == "preferencje":
            with edukacja_okno.OknoPreferencji(self, u, self.wyglad()) as okno:
                okno.ShowModal()
                wynik = okno.wynik
            if wynik is not None:
                niez, problemy = ust.zmien(logika.sciezka_ustawien(), **wynik)
                self.reka = niez["reka"]
                self.odswiez_podglad()
                self.komunikat(" ".join(problemy) if problemy else
                               "Preferencje nauki zapisane.", mow=True)
        elif wybor == "diagnoza":
            with edukacja_okno.OknoDiagnozy(self, self.wyglad(), self.wypowiedz) as okno:
                okno.ShowModal()
                wynik = okno.wynik
            if wynik:
                poziom, celnosc, tempo = wynik
                _, problemy = ust.zmien(logika.sciezka_ustawien(),
                                        poziom_edukacyjny=poziom)
                opis = ("Sugerowany poziom: {}. Celność: {}%. Tempo: {} znaków/min. "
                        "To rekomendacja do nauki, nie egzamin. "
                        "W centrum nauki możesz rozpocząć dobrany kurs.").format(
                            dict(edukacja.POZIOMY)[poziom], celnosc, tempo)
                edukacja_okno.komunikat(self, opis + (" " + " ".join(problemy)
                                                       if problemy else ""))
        elif wybor == "skroty":
            edukacja_okno.quiz(self)
        elif wybor == "import":
            with wx.FileDialog(self, "Importuj kurs (nazwa|tekst, jedna lekcja w linii)",
                    wildcard="Pliki tekstowe (*.txt)|*.txt",
                    style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as dialog:
                if dialog.ShowModal() == wx.ID_OK:
                    nowe, opis = edukacja.importuj_kurs(dialog.GetPath(),
                        self.sciezka_moich_lekcji(), [n for n, _ in LEKCJE_PROGRAMU])
                    if nowe:
                        self.odswiez_lekcje()
                    edukacja_okno.komunikat(self, opis)
        elif wybor == "edytor":
            self.edytuj_lekcje()
        elif wybor == "raport":
            if profile.blad:
                edukacja_okno.komunikat(self, profile.blad)
            else:
                with edukacja_okno.OknoRaportuNauczyciela(
                        self, edukacja_okno.raport_profili(profile), self.wyglad()) as okno:
                    okno.ShowModal()
        self.wejscie.SetFocus()

    def wybierz_profil_ucznia(self, profile):
        ident = edukacja_okno.wybierz_profil(self, profile)
        if ident is None or ident == profile.aktywny:
            return
        if self.wejscie.GetValue() and not self.cwiczenie.ukonczone:
            if wx.MessageBox("Zmiana profilu zakończy bieżące, nieukończone "
                             "ćwiczenie. Czy kontynuować?", "Zmiana profilu",
                             wx.YES_NO | wx.NO_DEFAULT, self) != wx.YES:
                return
        przelacz = getattr(self, "zmien_profil_callback", None)
        if przelacz is None:
            self.komunikat("Zmiana profilu dostępna po normalnym uruchomieniu programu.",
                           mow=True)
            return
        wx.CallAfter(przelacz, ident)

    def znajdz_lekcje(self, event=None):
        """Ctrl+F: spis lekcji z wyszukiwaniem i stanem zaliczenia."""
        with spis_lekcji_okno.OknoSpisuLekcji(
                self, self.wypowiedz, logika.wczytaj_historie(), LEKCJE,
                biezaca=self.wybor.GetStringSelection(),
                wyglad=self.wyglad(), dzial=dzial) as okno:
            okno.ShowModal()
            nazwa = okno.wybrana
        if nazwa in nazwy_lekcji():
            self.wczytaj_lekcje(nazwy_lekcji().index(nazwa))
        else:
            self.wejscie.SetFocus()

    def trening_skrotow(self, event=None):
        """F9: program mówi czynność, a osoba naciska jej skrót."""
        with skroty_trening_okno.OknoTreninguSkrotow(
                self, self.wypowiedz, wyglad=self.wyglad(),
                dzwieki=dzwieki) as okno:
            okno.ShowModal()
        self.wejscie.SetFocus()

    def klawiatura_numeryczna(self, event=None):
        """Ctrl+Shift+N: cyfry i działania na bloku po prawej stronie."""
        with numeryczna_okno.OknoKlawiaturyNumerycznej(
                self, self.wypowiedz, wyglad=self.wyglad(),
                dzwieki=dzwieki) as okno:
            okno.ShowModal()
        self.wejscie.SetFocus()

    def zlap_klawisz(self, event=None):
        """Gra na szybkie znajdowanie klawiszy. Nie zapisuje wyników."""
        with gra_klawisze_okno.OknoGry(
                self, self.wypowiedz, wyglad=self.wyglad(),
                dzwieki=dzwieki) as okno:
            okno.ShowModal()
        self.wejscie.SetFocus()
