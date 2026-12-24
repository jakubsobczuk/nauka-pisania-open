"""Uruchamia testy w osobnych procesach i na izolowanych pulpitach Windows."""
import os,re,sys,time,tempfile,subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
LIMIT_S = max(60,int(os.environ.get("TEST_LIMIT_S","1500")))

def uruchom_testy(katalog):
    """Wszystkie testy równolegle. {plik: {passed, failed, error, skipped}}, linie."""
    rdzenie = max(2, min(6, (os.cpu_count() or 4) - 2))
    czesci = []
    for sciezka in sorted(katalog.glob("test_*.py")):
        tresc = sciezka.read_text("utf-8")
        okna = "wx.App" in tresc
        n = max(1, min(8, tresc.count("\ndef test_") // 12)) if okna else 1
        czesci += [(not okna, sciezka.name, i, n) for i in range(n)]
    zadania, wyniki, zebrane, linie = [], {}, {}, []
    koniec = time.monotonic() + LIMIT_S
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        for _, plik, i, n in sorted(czesci):
            while (sum(z[2].poll() is None for z in zadania) >= rdzenie
                   and time.monotonic() < koniec):
                time.sleep(0.05)
            if time.monotonic() >= koniec:
                linie.append("FAILED {} nie uruchomiono przed limitem czasu".format(plik))
                break
            env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONPATH=os.pathsep.join(map(str,(ROOT / "src", ROOT / "tests", ROOT / "scripts"))),
                       TEST_CZESC="{}/{}".format(i, n))
            dziennik = Path(tmp) / "{}.{}.log".format(plik, i)
            with open(dziennik, "w", encoding="utf-8") as f:
                zadania.append((plik, dziennik, subprocess.Popen(
                    [sys.executable, "-m", "pytest", "-q", "-s", "-p", "test_windows",
                     "-p", "no:cacheprovider", "--tb=short", "-rfE", str(katalog / plik)],
                    cwd=ROOT, env=env, stdout=f, stderr=subprocess.STDOUT)))
        for plik, dziennik, proces in zadania:
            try:
                proces.wait(max(0.1, koniec - time.monotonic()))
            except subprocess.TimeoutExpired:
                proces.kill()
                proces.wait()
                linie.append("FAILED {} przekroczony czas {} s".format(plik, LIMIT_S))
            if proces.returncode != 0:
                linie.append("FAILED {} proces pytest zakończył się kodem {}".format(plik, proces.returncode))
            tresc = dziennik.read_text("utf-8", "replace")
            wynik = wyniki.setdefault(
                plik, dict.fromkeys(("passed", "failed", "error", "skipped"), 0))
            koncowka = tresc.strip().splitlines()[-1:] or [""]
            for ile, co in re.findall(r"(\d+) (passed|failed|error|skipped)",
                                      koncowka[0]):
                wynik[co] += int(ile)
            zebrane[plik] = max(zebrane.get(plik, 0), *map(int, re.findall(
                r"ZEBRANO (\d+)", tresc) or [0]), 0)
            # Tylko raport pytest, nie to, co testy same wypisały na ekran.
            opisy = re.search(r"(?s)\n=+ (?:FAILURES|ERRORS) =+\n.*", tresc)
            lista = tresc.partition(" short test summary info ")[2]
            linie += [w for w in (opisy.group(0) if opisy else "").splitlines()
                      if w.startswith("E   ")]
            linie += [w for w in lista.splitlines()
                      if w.startswith(("FAILED", "ERROR"))]
    for plik, wynik in wyniki.items():
        if sum(wynik.values()) != zebrane[plik] or not zebrane[plik]:
            linie.append("FAILED {}: wykonano {} z {} testów".format(
                plik, sum(wynik.values()), zebrane[plik]))
    return wyniki, linie

def pytest_configure(config):
    if sys.platform != "win32" or "TEST_CZESC" not in os.environ:
        return
    import ctypes
    u = ctypes.WinDLL("user32", use_last_error=True)
    u.CreateDesktopW.restype = ctypes.c_void_p
    u.CreateDesktopW.argtypes = [ctypes.c_wchar_p, ctypes.c_void_p,
                                 ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint,
                                 ctypes.c_void_p]
    u.SetThreadDesktop.argtypes = [ctypes.c_void_p]
    pulpit = u.CreateDesktopW("NaukaPisaniaTest{}".format(os.getpid()), None, None, 0,
                              0x10000000, None)
    if pulpit:
        u.SetThreadDesktop(pulpit)


def pytest_collection_modifyitems(config, items):
    i, n = map(int, os.environ.get("TEST_CZESC", "0/1").split("/"))
    print("\nZEBRANO", len(items))
    config.hook.pytest_deselected(
        items=[t for k, t in enumerate(items) if k % n != i])
    items[:] = [t for k, t in enumerate(items) if k % n == i]


if __name__ == "__main__":
    wyniki, linie = uruchom_testy(ROOT / "tests")
    for linia in linie[:100]: print(linia)
    razem = {k: sum(w[k] for w in wyniki.values()) for k in ("passed", "failed", "error", "skipped")}
    print("Zielone {passed}, czerwone {failed}, błędy {error}, pominięte {skipped}.".format(**razem))
    sys.exit(1 if linie or razem["failed"] or razem["error"] or not razem["passed"] else 0)
