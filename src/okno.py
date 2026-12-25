"""Główne okno programu: wybór lekcji, wpisywanie, komunikaty, statystyki.

Wszystko obsłużalne klawiaturą: kolejność Tab zgodna z kolejnością tworzenia
kontrolek, skróty klawiszowe w menu (Ctrl+N, Ctrl+R, Ctrl+U, Ctrl+S, Ctrl+D,
Ctrl+B, Ctrl+Y, Ctrl+T, Ctrl+Shift+T, Ctrl+przecinek, Ctrl+Q).
Komunikaty trafiają do pola tekstowego, które czyta NVDA.
"""

import wx

import cwiczenia_adaptacyjne
import czytanie
import dyktando
import dzwieki
import dziennik
import glosy
import logika
import klawiatura_widok
import menu
import motyw
import naprawa_danych
import o_lekcji
import pierwsze_kroki
import plan_nauki
import podrecznik
import stan_klawiatury
import tekst_pisania
import tekst_ukonczenia
import statystyki as zestawienia
import tekst_wlasny
import uklad_okna
import ustawienia as ust
import wymowa
from cwiczenie import Cwiczenie
from lekcje import LEKCJE, nazwy_lekcji, dolacz_wlasne, dzial
from menu import *  # noqa: F401,F403  (numery ID_)
from mowa import Mowca
from okna_dodatkowe import OknaDodatkowe


# Flagę MOWIE testy ustawiają na False, żeby nie mówić podczas testów.
MOWIE = True
NOTATKA_BEZ_MOWY = ("Mowa jest niedostępna. Sprawdź ustawienia mowy lub NVDA.")

PODPOWIEDZ = "Enter: dalej, Ctrl+R: powtórz."
PODPOWIEDZ_WLASNY = "Ctrl+R: powtórz, Ctrl+N: następna lekcja."
PODPOWIEDZ_DYKTANDO = "Enter: dalej, Ctrl+Y: powtórz dyktando."
NIEZAPISANY = " Nie udało się zapisać postępu."


class GlowneOkno(OknaDodatkowe, wx.Frame):
    def __init__(self):
        super().__init__(None, title="Nauka pisania")
        motyw.rozmiar_okna(self, 900, 700)
        # Najpierw ratunek: dalej program zapisuje już nowe pliki.
        uwagi = " ".join(naprawa_danych.sprawdz(nazwy_lekcji()))
        self.cwiczenie = Cwiczenie("")
        self.sesja_pliku = None
        self.tryb_wlasny = False
        self.timer = wx.Timer(self)
        self.mowa = True
        self.oglaszanie = "bledy"
        self.mowca = Mowca()
        self._mowa_zgloszona = False
        if hasattr(self.mowca, "zapisuj_bledy"):
            self.mowca.zapisuj_bledy(self._zapisz_blad_mowy)
        self.przerywaj_mowe = True
        self.uzyte_dyktanda = []
        self.plan = []  # pozostałe ćwiczenia treningu, pierwsze jest bieżące
        self.teksty_treningu = {}
        self._utworz_menu()
        dolacz_wlasne(self.sciezka_moich_lekcji())
        self.reka = logika.wczytaj_ustawienia()["reka"]
        uklad_okna.zbuduj(self)
        self._podpij_zdarzenia()
        self.ignoruj_check.SetValue(logika.wczytaj_ustawienia()["ignoruj_wielkosc"])
        # Za pierwszym razem zaraz pada pytanie o pierwsze kroki i ucięłoby
        # nazwę lekcji. Program mówi ją dopiero po tym pytaniu.
        self.mowa = (logika.wczytaj_ustawienia()["mowa"]
                     and not pierwsze_kroki.czy_zapytac(
                         logika.wczytaj_ustawienia(), logika.wczytaj_historie()))
        self.oglaszanie = logika.wczytaj_ustawienia()["oglaszanie"]
        # Nazwa przed numerem: numery zmieniają się po dodaniu lekcji.
        u = logika.wczytaj_ustawienia()
        ostatnia = naprawa_danych.ostatnia_lekcja(
            u["ostatnia_lekcja_nazwa"], logika.wczytaj_historie(), nazwy_lekcji())
        if ostatnia:
            self.wczytaj_lekcje(nazwy_lekcji().index(ostatnia))
        else:
            self.wczytaj_lekcje(u["ostatnia_lekcja"])
        # Ustawienie "domyślny tryb" = tryb uruchomieniowy: jeśli użytkownik
        # wybrał 60 lub 120 s, okno startuje od razu w trybie na czas.
        domyslny = logika._na_liczba(logika.wczytaj_ustawienia()["domyslny_tryb"])
        if domyslny > 0:
            self.start_tryb_czasowy(limit=int(domyslny))
        else:
            self.podpowiedz_startowa()
        self.mowa = logika.wczytaj_ustawienia()["mowa"]
        if uwagi:
            self.komunikat(self.komunikat_pole.GetValue() + " " + uwagi)
            self.dopowiedz(uwagi)
        self._ostrzez_o_glosie()
        self.zastosuj_wyglad()
        self.Centre()

    def _utworz_menu(self):
        menu.zbuduj(self)
        self.Bind(wx.EVT_TIMER, self._on_timer)
        self.Bind(wx.EVT_ACTIVATE, self._aktywacja)
        self.Bind(wx.EVT_CLOSE, self._zamykanie)
        self.Bind(wx.EVT_CHAR_HOOK, self._skroty_widoku)

    def _skroty_widoku(self, event):
        if event.GetKeyCode() == wx.WXK_ESCAPE and self.IsFullScreen():
            self.przelacz_pelny_ekran()
        else:
            event.Skip()

    def zakoncz(self, event=None):
        self.Close()

    def _podpij_zdarzenia(self):
        self.wybor.Bind(wx.EVT_CHOICE, self.zmien_lekcje)
        self.ignoruj_check.Bind(wx.EVT_CHECKBOX, self.zmien_ignoruj)
        self.wejscie.Bind(wx.EVT_TEXT, self.sprawdz)
        self.wejscie.Bind(wx.EVT_TEXT_ENTER, self.enter_w_polu)
        self.przycisk_start.Bind(wx.EVT_BUTTON, self.pokaz_start)
        self.przycisk_nast.Bind(wx.EVT_BUTTON, self.nastepna_lekcja)
        self.przycisk_powtorz.Bind(wx.EVT_BUTTON, self.powtorz_lekcje)
        self.przycisk_postepy.Bind(wx.EVT_BUTTON, self.podsumowanie)
        self.przycisk_koniec.Bind(wx.EVT_BUTTON, lambda event: self.Close())

    def wczytaj_lekcje(self, indeks, przenies_fokus=True):
        """Wczytuje lekcję; przenies_fokus=False przy wyborze z listy.

        Wybór z listy nie zabiera fokusu i nie mówi komunikatu (NVDA sam
        czyta pozycję listy); Ctrl+N, Ctrl+R i start programu działają jak
        dotąd: przenoszą fokus do pola pisania i mówią.
        """
        indeks = indeks % len(LEKCJE)
        nazwa, wzorzec = LEKCJE[indeks]
        # Z3/R1.3: zapisuj tylko gdy wartość się faktycznie zmieniła —
        # przeglądanie listy strzałkami nie powinno pisać pliku za każdym
        # razem (przy szybkim przeglądaniu byłyby setki zapisów na dysk).
        ustawienia = logika.wczytaj_ustawienia()
        if (ustawienia.get("ostatnia_lekcja") != indeks
                or ustawienia.get("ostatnia_lekcja_nazwa") != nazwa):
            ustawienia["ostatnia_lekcja"] = indeks
            ustawienia["ostatnia_lekcja_nazwa"] = nazwa
            logika.zapisz_ustawienia(ustawienia)
        self.wybor.SetStringSelection(nazwa)
        self.tryb_wlasny = False
        self.plan = []
        self._nowe_cwiczenie(wzorzec)
        self.komunikat("Lekcja: {}. Wpisz podany tekst, F2 go czyta. {}".format(
            nazwa, stan_klawiatury.rada_na_start(wzorzec)).rstrip(),
            mow=przenies_fokus)
        if przenies_fokus:
            self.wejscie.SetFocus()

    def zmien_lekcje(self, event):
        self.wczytaj_lekcje(self.wybor.GetSelection(), przenies_fokus=False)

    def zmien_ignoruj(self, event=None):
        """Zapamiętuje opcję ignorowania wielkości liter i przelicza bieżący tekst."""
        ustawienia = logika.wczytaj_ustawienia()
        ustawienia["ignoruj_wielkosc"] = bool(self.ignoruj_check.GetValue())
        logika.zapisz_ustawienia(ustawienia)
        self.sprawdz()

    def nastepna_lekcja(self, event=None):
        nastepna = self.wybor.GetSelection() + 1
        self.wczytaj_lekcje(nastepna)
        if nastepna == len(LEKCJE):
            self.komunikat("To była ostatnia lekcja, zaczynam od początku. "
                           + self.komunikat_pole.GetValue(), mow=True)

    def powtorz_lekcje(self, event=None):
        if self.cwiczenie.limit:
            self.start_tryb_czasowy(limit=self.cwiczenie.limit)
        elif self.plan:
            self.start_cwiczenia()
        elif self.sesja_pliku is not None:
            self.zacznij_fragment(self.sesja_pliku)
        elif self.tryb_wlasny:
            self.wlasny_tekst(tekst=self.aktualny_wzor)
        else:
            self.wczytaj_lekcje(self.wybor.GetSelection())

    def sprawdz(self, event=None):
        """Każda zmiana w polu „Twój tekst”."""
        self.odswiez_podglad()
        cwiczenie, tekst = self.cwiczenie, self.wejscie.GetValue()
        if cwiczenie.ukonczone:
            if len(tekst) > len(cwiczenie.tekst) and not self.podpowiedziano:
                self.podpowiedziano = True
                self.dopowiedz(PODPOWIEDZ_WLASNY if self.tryb_wlasny else
                               PODPOWIEDZ_DYKTANDO if cwiczenie.dyktando else
                               PODPOWIEDZ)
            return
        zmiana = cwiczenie.wpisz(tekst, self.ignoruj_check.GetValue())
        if not tekst:
            self.statyki_etykieta.SetLabel(uklad_okna.BEZ_WYNIKU)
            self.komunikat("Dyktando: pole jest puste. F2 powtarza tekst."
                           if cwiczenie.dyktando else
                           "Zacznij wpisywać tekst lekcji.")
        elif not cwiczenie.dyktando:
            self._po_zmianie(zmiana)
        # Dyktando bez podpowiedzi: ani dźwięk, ani komunikat nie zdradza błędu.
        elif zmiana.gotowe:
            self.zakoncz_dyktando()
        else:
            self.komunikat("Dyktando: wpisano {} znaków.".format(len(tekst)),
                           zapamietaj=False)

    def _po_zmianie(self, zmiana):
        """Dźwięk, wynik na żywo i komunikat po zmianie wpisanego tekstu."""
        tekst, wzorzec = self.cwiczenie.tekst, self.cwiczenie.wzorzec
        if zmiana.przybylo:
            # Dźwięk tylko przy nowym miejscu błędu, nie przy każdym
            # następnym znaku.
            if zmiana.nowy_blad:
                dzwieki.bledny_znak()
            elif zmiana.pozycja < 0 and dzwieki.kazdy_znak_dzwieki():
                dzwieki.poprawny_znak()
        self.statyki_etykieta.SetLabel(self.cwiczenie.na_zywo())
        if zmiana.gotowe:
            self.ukoncz_lekcje()
            return
        msg, do_mowy = tekst_pisania.komunikat_pisania(
            tekst, wzorzec, zmiana.pozycja, zmiana.nowy_blad, zmiana.przypomnij)
        o_bledzie = zmiana.nowy_blad or zmiana.przypomnij
        self.komunikat(
            msg, mow=zmiana.koniec_tekstu or (o_bledzie and self.oglaszanie != "nic"),
            do_mowy=do_mowy, zapamietaj=zmiana.koniec_tekstu or o_bledzie)
        if self.oglaszanie == "znaki" and zmiana.pozycja < 0 and zmiana.przybylo:
            self.wypowiedz(wymowa.nazwa_znaku(wzorzec[len(tekst)]))

    def start_tryb_czasowy(self, event=None, limit=None):
        """Rozpoczyna tryb na czas (60 lub 120 s) od bieżącej lekcji.

        Czas liczy się od wpisania pierwszego znaku. Gdy minie limit,
        program ogłasza koniec z wynikiem (celność i prędkość).
        Parameter limit (sekundy) pozwala wystartować z ustawieniem
        "domyślny tryb" bez zdarzenia menu.
        """
        if limit is None:
            identyfikator = event.GetId() if event is not None else ID_CAS_60
            limit = 120 if identyfikator == ID_CAS_120 else 60
        self.wczytaj_lekcje(self.wybor.GetSelection(), przenies_fokus=False)
        self.wejscie.SetFocus()
        self._nowe_cwiczenie(logika.tekst_na_czas(self.aktualny_wzor, limit), limit=limit)
        self.timer.Start(1000)
        self.komunikat(
            "Tryb na czas: {} sekund. Zacznij pisać, czas liczy się od "
            "pierwszego znaku.".format(limit),
            mow=True,
        )

    def _on_timer(self, event):
        """Co sekundę sprawdza, czy czas w trybie na czas nie minął."""
        if not self.cwiczenie.odliczanie:
            self.timer.Stop()
        elif self.cwiczenie.biegnie:
            zostalo = self.cwiczenie.limit - self.cwiczenie.czas()
            if 0 < zostalo <= 10 and not self.ostrzezono:
                self.ostrzezono = True
                self.wypowiedz("Zostało 10 sekund.")
            if zostalo <= 0:
                self.timer.Stop()
                self._koniec_czasu()

    def start_dyktando(self, event=None):
        """Ctrl+Y: dyktando — wzorzec jest mówiony, nie pokazany.

        Użytkownik pisze ze słuchu; po ukończeniu lekcji wzorzec
        wraca do pola.
        """
        nazwa, wzorzec = LEKCJE[self.wybor.GetSelection()]
        self.wczytaj_lekcje(self.wybor.GetSelection(), przenies_fokus=False)
        self.wejscie.SetFocus()
        self._nowe_cwiczenie(wzorzec, dyktando=True)
        self.komunikat(
            "Dyktando: {}. Pisz ze słuchu. F2 powtarza tekst, "
            "Enter kończy.".format(nazwa),
            mow=True,
        )
        self.przerywaj_mowe = False
        self.powiedz_wzorzec(czytanie.do_sluchania(wzorzec))
        self.przerywaj_mowe = True

    def _koniec_czasu(self):
        """Komunikat końca czasu: wynik z celnością, prędkością i postępem."""
        if self.cwiczenie.ukonczone:
            return
        tekst = self.wejscie.GetValue()
        blad = logika.pierwszy_blad(tekst, self.aktualny_wzor,
                                    self.ignoruj_check.GetValue())
        uwaga, znaki = "", len(tekst)
        if blad >= 0:
            # Dalej mógł wpisać cokolwiek, wynik byłby fałszywie dobry.
            znaki = blad
            uwaga = " Tekst od błędu na pozycji {} się nie liczy.".format(blad + 1)
        wpis = self.cwiczenie.zakoncz(znaki, self._nazwa_cwiczenia())
        if znaki > 0:
            zapis = self._zapisz_sesje(wpis)
        else:
            # Zero zgodnych znaków: pole puste albo pierwszy znak błędny.
            # Nie ma czego zapisywać (niezmiennik: wpisy mają znaki > 0).
            zapis = " Postęp nie zapisany: brak zgodnych znaków ze wzorem."
        self.komunikat(
            "Czas minął! Wpisano {} z {} znaków. Celność {}%, prędkość {}."
            "{} {}".format(znaki, len(self.aktualny_wzor),
                           zestawienia.liczba(wpis["celnosc"]),
                           zestawienia.tempo(wpis["znaki_na_minute"]),
                           uwaga + zapis, PODPOWIEDZ),
            mow=True,
        )

    def _zamykanie(self, event):
        """Zatrzymuje timer przed zamknięciem okna."""
        self.timer.Stop()
        event.Skip()

    def ukoncz_lekcje(self):
        self.timer.Stop()
        cwiczenie = self.cwiczenie
        wpis = cwiczenie.zakoncz(len(cwiczenie.wzorzec), self._nazwa_cwiczenia())
        # Melodia dopiero po zmierzeniu czasu, żeby jej trwania nie
        # było widać w wyniku lekcji.
        dzwieki.ukonczenie()
        celnosc, na_minute = wpis["celnosc"], wpis["znaki_na_minute"]
        self.statyki_etykieta.SetLabel(
            "Celność: {}%, prędkość: {} znak/min".format(celnosc, na_minute)
        )
        if self.tryb_wlasny:
            if self.sesja_pliku is not None:
                self.dokoncz_fragment(celnosc, na_minute)
            else:
                self.komunikat(
                    "Ćwiczenie własnego tekstu ukończone! Celność {}%, prędkość {}. "
                    "Postęp nie zapisany. Ctrl+R: powtórz, Ctrl+N: następna lekcja.".format(
                        zestawienia.liczba(celnosc), zestawienia.tempo(na_minute)),
                    mow=True,
                )
            return
        zapis = self._zapisz_sesje(wpis)
        pierwszy = wpis["lekcja"] not in logika.wczytaj_wyniki()
        if self.plan:
            self.komunikat(
                "Ćwiczenie ukończone! Celność {}%.{} {}".format(
                    zestawienia.liczba(celnosc), zapis,
                    "Enter: następne ćwiczenie, Ctrl+R: powtórz."
                    if len(self.plan) > 1 else
                    "To było ostatnie. Enter kończy trening."), mow=True)
            return
        rekord, najlepsze = None, None
        if not cwiczenie.wklejono and not cwiczenie.limit:
            rekord = logika.zapisz_najlepszy_wynik(
                wpis["lekcja"], celnosc, na_minute)
            if not rekord:
                najlepsze = logika.wczytaj_wyniki().get(wpis["lekcja"])
        tekst = tekst_ukonczenia.tekst_ukonczenia(
            celnosc, na_minute, wklejono=cwiczenie.wklejono,
            limit_sesji=bool(cwiczenie.limit), rekord=rekord,
            pierwszy=pierwszy, najlepsze=najlepsze)
        # Udany zapis jest tylko na ekranie, mówiony byłby po każdej lekcji.
        self.komunikat(tekst + zapis + " " + PODPOWIEDZ, mow=True, do_mowy=(
            tekst + zapis.replace(" Postęp zapisany.", "") + " " + PODPOWIEDZ))

    def wlasny_tekst(self, event=None, tekst=None, powitanie=None):
        """Tryb własnego tekstu (Ctrl+U): ćwiczymy na tekście podanym przez użytkownika.

        tekst=None otwiera dialog (interaktywnie); testy podają tekst jawnie.
        Pusty tekst anuluje. Ukończenie własnego tekstu nie zapisuje postępu.
        """
        if tekst is None:
            dialog = wx.TextEntryDialog(
                self, "Wpisz tekst do ćwiczenia (Enter rozpocznie, Esc anuluje):",
                "Własny tekst", "",
            )
            if dialog.ShowModal() != wx.ID_OK:
                dialog.Destroy()
                return
            tekst = dialog.GetValue()
            dialog.Destroy()
        tekst, zmieniono = tekst_wlasny.oczysc(tekst)
        if not tekst:
            self.komunikat("Własny tekst anulowany, zostaję przy lekcji.", mow=True)
            return
        self.tryb_wlasny = True
        self.plan = []
        self._nowe_cwiczenie(tekst)
        self.komunikat(
            powitanie or "Tryb własnego tekstu: {} znaków. Wpisz podany tekst. "
            "Postęp tej lekcji nie będzie zapisywany.{}".format(
                len(tekst),
                " Znaki spoza klawiatury zamieniłem na zwykłe." if zmieniono else ""),
            mow=True,
        )
        self.wejscie.SetFocus()

    def trudne_znaki(self, event=None):
        """Ctrl+D: raport trudnych znaków na podstawie zapisanych błędów bieżącej lekcji."""
        naj = logika.najtrudniejsze_znaki(self.cwiczenie.bledy, n=5)
        self.komunikat(logika.opis_trudnych_znakow(naj), mow=True)

    def podsumowanie(self, event=None):
        wpisy = logika.wczytaj_postepy()
        celnosc, na_minute = logika.podsumowanie_postepow(wpisy)
        komunikat = (
            "Zapisane postępy: {} {}, średnia celność {}%, "
            "średnia prędkość {}.".format(
                len(wpisy),
                logika.odmien(len(wpisy), "lekcja", "lekcje", "lekcji"),
                zestawienia.liczba(celnosc), zestawienia.tempo(na_minute))
        )
        rekordy = logika.wczytaj_wyniki()
        nazwa = LEKCJE[self.wybor.GetSelection()][0]
        if nazwa in rekordy:
            komunikat += (" Najlepszy wynik tej lekcji: {}, "
                          "celność {}%, prędkość {}.".format(
                              nazwa, zestawienia.liczba(rekordy[nazwa][0]),
                              zestawienia.tempo(rekordy[nazwa][1])))
        if rekordy:
            komunikat += " Lekcje z rekordem: {} z {}.".format(
                len(rekordy), len(LEKCJE))
        self.komunikat(komunikat, mow=True)

    def statystyki_okno(self, event=None):
        """Ctrl+B: krótkie podsumowanie historii, jedna informacja w linii."""
        self.komunikat(
            zestawienia.opis_podsumowania(logika.wczytaj_historie()), mow=True)

    def komunikat(self, tekst, mow=False, do_mowy=None, zapamietaj=True):
        """Pokazuje komunikat; przy mow=True mówi go albo tekst do_mowy."""
        if NIEZAPISANY in tekst:  # najważniejsze na początek, też na brajlu
            tekst = NIEZAPISANY.strip() + " " + tekst.replace(NIEZAPISANY, "")
            if do_mowy:
                do_mowy = (NIEZAPISANY.strip() + " "
                           + do_mowy.replace(NIEZAPISANY, ""))
        self.komunikat_pole.SetValue(tekst)
        if zapamietaj or mow:
            self.do_powtorzenia = do_mowy or tekst
        if mow:
            self.wypowiedz(do_mowy or tekst)

    def wypowiedz(self, tekst):
        """Mówi tekst przez czytnik ekranu i przerywa poprzedni komunikat."""
        if MOWIE and self.mowa and tekst:
            udana = self.mowca.powiedz(tekst, przerwij=self.przerywaj_mowe)
            if udana is not False:
                self._mowa_zgloszona = False
            elif not self._mowa_zgloszona:
                # Osoba niewidoma inaczej nie wie, dlaczego jest cisza.
                self._mowa_zgloszona = True
                self.komunikat_pole.SetValue(
                    self.komunikat_pole.GetValue() + " " + NOTATKA_BEZ_MOWY)

    def _zapisz_blad_mowy(self, nazwa_typu):
        """Zapisuje w dzienniku tylko pierwszy blad mowy z serii."""
        if not self._mowa_zgloszona:
            dziennik.zapisz_zdarzenie(
                "Blad mowy: " + nazwa_typu, logika.sciezka_postepow().parent)

    def sprawdz_mowe(self, event=None):
        """Próba dostępności mowy bez zmiany miejsca pisania."""
        if not MOWIE or not self.mowa:
            self.komunikat("Mówienie komunikatów jest wyłączone. Włącz je w ustawieniach.")
            return
        proba = "Próba mowy. Jeśli słyszysz ten komunikat, mowa działa."
        if not self.mowca.powiedz(proba, przerwij=True):
            self.komunikat("Nie udało się przekazać komunikatu do syntezatora. "
                           "Sprawdź, czy czytnik ekranu działa, i spróbuj ponownie.")
            return
        glos = self.mowca.glos_windows()
        czym = ("Mówi NVDA." if glos is None else
                "NVDA nie działa. Mówi głos Windows: {}.".format(glos.nazwa))
        self.komunikat(proba + " " + czym)
        self.dopowiedz(czym)
        self._ostrzez_o_glosie()

    def _ostrzez_o_glosie(self):
        """Obcy głos czyta polskie komunikaty niezrozumiale."""
        glos = self.mowca.glos_windows()
        if glos is not None and not glos.polski:
            self.komunikat(self.komunikat_pole.GetValue() + " " + glosy.BRAK_POLSKIEGO)
            self.dopowiedz(glosy.BRAK_POLSKIEGO_ANG)

    def _nowe_cwiczenie(self, wzorzec, dyktando=False, limit=0):
        """Tu zaczyna się każde ćwiczenie, z czystym polem i stanem."""
        self.timer.Stop()
        self.cwiczenie = Cwiczenie(wzorzec, dyktando, limit)
        self.sesja_pliku = None
        self.podpowiedziano = False
        self.ostrzezono = False
        self.wzor.SetValue("" if dyktando else wzorzec)
        self.wejscie.SetValue("")
        self.statyki_etykieta.SetLabel(uklad_okna.BEZ_WYNIKU)
        self.odswiez_podglad()

    @property
    def aktualny_wzor(self):
        """Tekst do wpisania."""
        return self.cwiczenie.wzorzec

    def _nazwa_cwiczenia(self):
        """Pod tą nazwą wynik trafia do historii."""
        return (self.plan[0].nazwa if self.plan
                else LEKCJE[self.wybor.GetSelection()][0])

    def odswiez_podglad(self):
        ze_sluchu = self.cwiczenie.ze_sluchu
        self.podglad.ustaw(self.aktualny_wzor, self.wejscie.GetValue(),
                           self.ignoruj_check.GetValue(), ze_sluchu)
        if self.postep_lekcji.IsShown() == ze_sluchu:
            self.postep_lekcji.Show(not ze_sluchu)
            self.etykieta_postepu.Show(not ze_sluchu)
            panel = self.postep_lekcji.GetParent()
            panel.Layout()
            panel.FitInside()
        zakres = 100 if ze_sluchu else max(1, len(self.aktualny_wzor))
        if self.postep_lekcji.GetRange() != zakres:
            self.postep_lekcji.SetRange(zakres)
        wartosc = 0 if ze_sluchu else min(self.podglad.pozycja, zakres)
        if self.postep_lekcji.GetValue() != wartosc:
            self.postep_lekcji.SetValue(wartosc)
        znak = self._cel_klawisza()
        self.klawiatura_widok.ustaw(znak, ze_sluchu, self.podglad.blad, self.reka)
        opis = klawiatura_widok.wskazowka(znak, ze_sluchu, self.reka)
        if opis != self.wskazowka_klawisza.GetLabel():
            self.wskazowka_klawisza.SetLabel(opis)

    def _cel_klawisza(self):
        if self.cwiczenie.ze_sluchu:
            return ""
        return self.aktualny_wzor[self.podglad.pozycja:self.podglad.pozycja + 1]

    def powiedz_klawisz(self, event=None):
        """Dźwiękowy odpowiednik mapy wizualnej, bez zdradzania dyktanda."""
        self.wypowiedz(klawiatura_widok.wskazowka(
            self._cel_klawisza(), self.cwiczenie.ze_sluchu, self.reka))

    def czytaj_wzorzec(self, event=None):
        """F2: cały tekst do wpisania, zbitki liter po jednej."""
        # Tekst na czas to ta sama lekcja powtórzona wiele razy.
        tekst = (LEKCJE[self.wybor.GetSelection()][1] if self.cwiczenie.limit
                 else self.aktualny_wzor)
        self.powiedz_wzorzec(czytanie.do_sluchania(tekst))

    def czytaj_dalej(self, event=None):
        """F3: najbliższe słowo do wpisania."""
        slowo = self._najblizsze_slowo()
        self.powiedz_wzorzec(
            czytanie.kawalek(slowo) if slowo else "Koniec tekstu.")

    def powtorz_komunikat(self, event=None):
        """F5: ostatni komunikat jeszcze raz."""
        self.wypowiedz(self.do_powtorzenia)

    def stan_cwiczenia(self, event=None):
        """F4: ile wpisano, gdzie jest błąd i ile czasu zostało."""
        self.wypowiedz(self.cwiczenie.stan(
            self.wejscie.GetValue(), self.ignoruj_check.GetValue()))

    def enter_w_polu(self, event=None):
        """Enter: kończy dyktando, po lekcji daje następną, inaczej mówi stan."""
        ukonczone = self.cwiczenie.ukonczone
        if self.cwiczenie.ze_sluchu:
            self.zakoncz_dyktando()
        elif ukonczone and self.plan:
            self.nastepne_cwiczenie()
        elif ukonczone and self.tryb_wlasny:
            self.wypowiedz(self.komunikat_pole.GetValue())  # wynik i co dalej
        elif ukonczone:
            self.nastepna_lekcja()
        else:
            self.stan_cwiczenia()

    def zakoncz_dyktando(self):
        """Porównuje dyktando słowami, mówi wynik i zapisuje sesję."""
        tekst = self.wejscie.GetValue()
        if not tekst.strip():
            self.komunikat("Najpierw coś wpisz. F2 powtarza tekst.", mow=True)
            return
        wynik, wpis = self.cwiczenie.zakoncz_dyktando(
            tekst, self._nazwa_cwiczenia(), self.ignoruj_check.GetValue())
        dzwieki.ukonczenie()
        self.wzor.SetValue(self.aktualny_wzor)
        self.odswiez_podglad()
        zapis = self._zapisz_sesje(wpis)
        zdania = ["Dyktando zakończone. Dobrze: {} z {} słów, celność {}%.".format(
            wynik["zgodne"], wynik["slowa"],
            zestawienia.liczba(wynik["celnosc"]))]
        zdania += [dyktando.opis_roznicy(*para) for para in wynik["roznice"][:5]]
        co_dalej = " " + PODPOWIEDZ_DYKTANDO
        krotko = zdania[:3] + ["Pozostałe błędy są w polu Komunikat."] * (len(zdania) > 3)
        self.komunikat(
            " ".join(zdania) + zapis + co_dalej, mow=True,
            do_mowy=" ".join(krotko) + zapis.replace(" Postęp zapisany.", "") + co_dalej)

    def _zapisz_sesje(self, wpis):
        """Zapisuje sesję i zwraca zdanie o zapisie do komunikatu."""
        if self.plan:
            wpis["tryb"] = "trening"
        if self.cwiczenie.limit:
            wpis["tryb"] = "na czas {}".format(self.cwiczenie.limit)
        if logika.zapisz_wynik_sesji(wpis):
            return " Postęp zapisany." + self.zdanie_o_celu(wpis["czas_s"])
        return NIEZAPISANY

    def dopowiedz(self, tekst):
        """Mówi tekst po poprzednim komunikacie, bez przerywania go."""
        self.przerywaj_mowe = False
        self.wypowiedz(tekst)
        self.przerywaj_mowe = True

    def nastepne_cwiczenie(self):
        """Przechodzi dalej w treningu, a po ostatnim wraca do lekcji."""
        reszta = self.plan[1:]
        self.wczytaj_lekcje(self.wybor.GetSelection(), przenies_fokus=False)
        self.wejscie.SetFocus()
        if reszta:
            self.plan = reszta
            self.start_cwiczenia()
        else:
            self.komunikat("Trening ukończony. "
                           + self.komunikat_pole.GetValue(), mow=True)

    def start_cwiczenia(self, wstep=""):
        """Zaczyna bieżące ćwiczenie treningu od początku."""
        self._nowe_cwiczenie(self.plan[0].tekst)
        self.komunikat("{}{}. {} Wpisz podany tekst.".format(
            wstep, self.plan[0].nazwa, self.plan[0].instrukcja), mow=True)
        self.wejscie.SetFocus()

    def trening(self, event=None):
        """Ctrl+G: ćwiczenia dobrane do znaków, które sprawiają kłopot."""
        teksty = dict(LEKCJE, **self.teksty_treningu)
        trudne = cwiczenia_adaptacyjne.trudnosci(logika.wczytaj_historie(), teksty)
        plan = cwiczenia_adaptacyjne.plan_cwiczen(trudne)
        if not plan:
            self.komunikat(cwiczenia_adaptacyjne.opis_planu(plan), mow=True)
            return
        self.wczytaj_lekcje(self.wybor.GetSelection(), przenies_fokus=False)
        self.wejscie.SetFocus()
        self.plan = plan
        self.teksty_treningu.update((c.nazwa, c.tekst) for c in plan)
        self.start_cwiczenia("Trening, ćwiczeń: {}. ".format(len(plan)))

    def o_biezacej_lekcji(self, event=None):
        """Ctrl+I: nowe klawisze lekcji, którym palcem je nacisnąć i dział."""
        indeks = self.wybor.GetSelection()
        poziom, temat = dzial(LEKCJE[indeks][0])
        miejsce = ("Poziom {}. Temat: {}.".format(poziom, temat)
                   if temat != poziom else temat + ".")  # własne lekcje
        self.komunikat(o_lekcji.opis(LEKCJE, indeks) + "\n" + miejsce, mow=True)

    def zacznij_fragment(self, sesja, przed=""):
        """Bieżący fragment pliku staje się wzorcem ćwiczenia."""
        self.wlasny_tekst(tekst=sesja.tekst, powitanie=(
            "{}{}, plik {}. Wpisz podany tekst, F2 czyta go w całości.".format(
                przed, sesja.numer().capitalize(), sesja.nazwa)))
        self.sesja_pliku = sesja  # dopiero teraz, bo wlasny_tekst ją zeruje

    def dokoncz_fragment(self, celnosc, na_minute):
        """Zapisuje zakładkę i przechodzi do następnego fragmentu pliku."""
        sesja = self.sesja_pliku
        wynik = "Fragment przepisany. Celność {}%, prędkość {}. ".format(
            zestawienia.liczba(celnosc), zestawienia.tempo(na_minute))
        if sesja.zalicz():
            # Po obsłudze klawisza: zmiana pola w środku EVT_TEXT psuje wx.
            wx.CallAfter(self.zacznij_fragment, sesja, wynik)
        else:
            self.sesja_pliku = None
            self.komunikat(wynik + "To był ostatni fragment pliku {}. "
                           "Ctrl+N: następna lekcja.".format(sesja.nazwa), mow=True)

    def _aktywacja(self, event):
        """Zegar stoi, gdy pisać się nie da: otwarty dialog albo inny program."""
        if event.GetActive():
            self.cwiczenie.wznow()
        else:
            self.cwiczenie.zatrzymaj()
        event.Skip()

    def podpowiedz_startowa(self):
        """Po starcie na zaliczonej lekcji mówi, jak pójść dalej."""
        nazwa = LEKCJE[self.wybor.GetSelection()][0]
        if nazwa in plan_nauki.zaliczone(logika.wczytaj_historie(), LEKCJE):
            dopisek = ("Ta lekcja jest już zaliczona. Ctrl+N: następna lekcja, "
                       "Ctrl+P: co dalej.")
            self.komunikat(self.komunikat_pole.GetValue() + " " + dopisek)
            self.dopowiedz(dopisek)  # bez urywania nazwy lekcji

    def pokaz_podrecznik(self, event=None):
        """Ctrl+F1: podręcznik jako strona w przeglądarce."""
        self.komunikat(podrecznik.otworz(logika.sciezka_ustawien().parent),
                       mow=True)

    def cofnij_do_bledu(self, event=None):
        """Ctrl+E: kasuje tekst od pierwszego błędu, żeby pisać dalej."""
        if self.cwiczenie.ze_sluchu:
            self.wypowiedz("W dyktandzie błędy poznasz po Enterze.")
            return
        if self.cwiczenie.ukonczone:
            self.wypowiedz("To ćwiczenie jest już skończone.")
            return
        tekst = self.wejscie.GetValue()
        ignoruj = self.ignoruj_check.GetValue()
        pozycja = logika.pierwszy_blad(tekst, self.aktualny_wzor, ignoruj)
        if pozycja < 0:
            self.wypowiedz("W tekście nie ma błędu.")
            return
        # Remove, a nie SetValue, żeby Ctrl+Z mogło oddać skasowany tekst.
        self.wejscie.Remove(pozycja, len(tekst))
        self.wejscie.SetInsertionPointEnd()
        self.wejscie.SetFocus()
        if not self.cwiczenie.ukonczone:  # skasowanie nadmiaru mogło skończyć lekcję
            self.komunikat("Cofnięte do błędu. Dalej: {}.".format(
                czytanie.kawalek(logika.nastepne_slowo(
                    tekst[:pozycja], self.aktualny_wzor, ignoruj))), mow=True)

    def zdanie_o_celu(self, czas_s):
        """Raz dziennie: ćwiczenie, które właśnie przekroczyło cel dnia."""
        cel = 60 * ust.cel_minut(logika.wczytaj_ustawienia())
        razem = plan_nauki.sekundy_dzisiaj(logika.wczytaj_historie())
        return " Cel na dziś osiągnięty." if razem - czas_s < cel <= razem else ""

    def _najblizsze_slowo(self):
        """Następne słowo do wpisania, a po końcu tekstu ""."""
        return self.cwiczenie.nastepne_slowo(
            self.wejscie.GetValue(), self.ignoruj_check.GetValue())

    def literuj(self, event=None):
        """F6: to samo słowo litera po literze, bo „rz” i „ż” brzmią tak samo."""
        self.powiedz_wzorzec(", ".join(map(
            wymowa.nazwa_znaku, self._najblizsze_slowo())) or "Koniec tekstu.")

    def tylko_glosem(self, tekst):
        """Mówi, ale nie pokazuje na monitorze brajlowskim (tekst dyktanda)."""
        self.mowca.na_brajl = False
        self.wypowiedz(tekst)
        self.mowca.na_brajl = True

    def powiedz_wzorzec(self, tekst):
        """Tekst do wpisania. W dyktandzie brajl zdradziłby pisownię."""
        if self.cwiczenie.ze_sluchu:
            self.tylko_glosem(tekst)
        else:
            self.wypowiedz(tekst)
