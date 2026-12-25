"""E2E wyłącznie na jednorazowym runnerze Windows: gotowy EXE, bez importowania src."""
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time
import zipfile

import win32api
import win32con
import win32gui
import win32process
import win32com.client

U = ctypes.WinDLL("user32", use_last_error=True)
U.SendMessageTimeoutW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM,
    wintypes.LPARAM, wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t)]
U.SendMessageTimeoutW.restype = wintypes.LPARAM

class GUI(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("flags", wintypes.DWORD)] + [
        (n, wintypes.HWND) for n in ("active", "focus", "capture", "menu", "move", "caret")
    ] + [("rect", wintypes.RECT)]

U.GetGUIThreadInfo.argtypes = [wintypes.DWORD, ctypes.POINTER(GUI)]
U.GetGUIThreadInfo.restype = wintypes.BOOL


def require(warunek, opis):
    if not warunek:
        raise AssertionError(opis)


def wait(f, opis, timeout=30):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        try:
            result = f()
            if result:
                return result
        except (OSError, win32gui.error):
            pass
        time.sleep(0.10)
    raise AssertionError("Timeout: " + opis)


def msg(hwnd, code, wp=0, lp=0):
    out = ctypes.c_size_t()
    if not U.SendMessageTimeoutW(hwnd, code, wp, lp, 2, 3000, ctypes.byref(out)):
        raise OSError("Okno nie odpowiada na komunikat Win32")
    return out.value


def label(hwnd):
    # GetWindowText nie odczytuje pól tekstowych innego procesu.
    n = min(msg(hwnd, win32con.WM_GETTEXTLENGTH), 8192)
    b = ctypes.create_unicode_buffer(n + 1)
    msg(hwnd, win32con.WM_GETTEXT, len(b), ctypes.addressof(b))
    return b.value


def children(hwnd):
    all_hwnds = []
    win32gui.EnumChildWindows(hwnd, lambda h, _: all_hwnds.append(h) or True, None)
    return [h for h in all_hwnds if win32gui.IsWindowVisible(h)]


def buttons(hwnd):
    return {label(h): h for h in children(hwnd)
            if win32gui.GetClassName(h).lower() == "button"}


def edits(hwnd):
    return [h for h in children(hwnd)
            if win32gui.GetClassName(h).lower().startswith(("edit", "richedit"))]


def focus(hwnd):
    t, _ = win32process.GetWindowThreadProcessId(hwnd)
    g = GUI()
    g.cbSize = ctypes.sizeof(g)
    return g.focus if U.GetGUIThreadInfo(t, ctypes.byref(g)) else None


def key(hwnd, vk):
    # Wiadomości klawiatury skierowane wyłącznie do naszego okna, nie
    # globalne SendInput. To nie jest test fizycznej klawiatury ani NVDA.
    scan = win32api.MapVirtualKey(vk, 0)
    win32gui.PostMessage(hwnd, win32con.WM_KEYDOWN, vk, 1 | (scan << 16))
    win32gui.PostMessage(hwnd, win32con.WM_KEYUP, vk, 1 | (scan << 16) | 0xC0000000)


def click(hwnd):
    # Natywne powiadomienie BN_CLICKED do rodzica, bez globalnego fokusu.
    cid = win32gui.GetDlgCtrlID(hwnd) & 0xFFFF
    win32gui.PostMessage(win32gui.GetParent(hwnd), win32con.WM_COMMAND, cid, hwnd)


def owned(hwnd, exe):
    if not win32gui.IsWindowVisible(hwnd):
        return False
    _, pid = win32process.GetWindowThreadProcessId(hwnd)
    h = None
    try:
        h = win32api.OpenProcess(0x410, False, pid)
        return Path(win32process.GetModuleFileNameEx(h, 0)).resolve() == exe.resolve()
    except (OSError, win32api.error):
        return False
    finally:
        if h:
            h.Close()


def windows(exe):
    result = []
    win32gui.EnumWindows(lambda h, _: result.append(h) or True, None)
    return [h for h in result if owned(h, exe)]


def start_dialog(exe):
    for h in windows(exe):
        if "Kontynuuj naukę" in buttons(h):
            return h
    return None


def app_frame(exe):
    for h in windows(exe):
        if "Ekran startowy" in buttons(h) and edits(h):
            return h
    return None


def load_history(data):
    p = data / "wyniki.jsonl"
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8-sig").splitlines() if l.strip()]


def run_app(exe, env):
    begin = time.monotonic()
    p = subprocess.Popen([str(exe)], cwd=exe.parent, env=env)
    try:
        start = wait(lambda: start_dialog(exe), "ekran startowy", 60)
        return p, start, round(time.monotonic() - begin, 3)
    except BaseException:
        stop(p)
        raise


def stop(p):
    if p.poll() is None:
        subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
        p.wait(timeout=15)


def close_app(p, exe, frame):
    win32gui.PostMessage(frame, win32con.WM_CLOSE, 0, 0)
    require(p.wait(timeout=30) == 0, "Aplikacja nie zakończyła się poprawnie")
    require(not windows(exe), "Pozostało okno aplikacji po zamknięciu")


def dismiss(start, exe):
    click(buttons(start)["Wróć do pisania"])
    return wait(lambda: app_frame(exe) if not start_dialog(exe) else None,
                "powrót z ekranu startowego")


def input_control(frame):
    return wait(lambda: next((h for h in edits(frame)
        if not (win32gui.GetWindowLong(h, win32con.GWL_STYLE) & 0x0800)), None),
        "edytowalne pole lekcji")


def exercise(exe, env, data, report, duplicate=False):
    p, start, seconds = run_app(exe, env)
    try:
        bs = buttons(start)
        require(all(n in bs for n in ("Kontynuuj naukę", "Wybierz lekcję",
            "Centrum nauki i profile", "Wróć do pisania")), "Niekompletny ekran startowy")
        report["czas_do_ekranu_startowego_s"] = seconds
        report["przyciski_startu"] = list(bs)
        f = focus(start)
        report["fokus_poczatkowy"] = label(f) if f and f in bs.values() else None
        if f == bs["Kontynuuj naukę"]:
            key(f, win32con.VK_TAB)
            try:
                new = wait(lambda: focus(start) if focus(start) not in (None, f) else None,
                           "Tab zmienia fokus", 3)
                report["tab"] = {"status": "zaliczony", "cel": label(new)}
            except AssertionError:
                report["tab"] = {"status": "niepotwierdzony", "powod": "Syntetyczny klawisz nie zmienil fokusu"}
        else:
            report["tab"] = {"status": "niepotwierdzony", "powod": "Runner nie udostepnil fokusu poczatkowego"}
        frame = dismiss(start, exe)
        edit = input_control(frame)
        readonly = [h for h in edits(frame) if h != edit]
        # Wzorzec pierwszej lekcji zaczyna sie od fff lub aaa. Nie korzystamy
        # z kodu aplikacji, czytamy tekst natywnej kontrolki.
        wzor = next((label(h) for h in readonly if label(h).startswith(("fff ", "aaa "))), "")
        require(0 < len(wzor) < 500 and "\r" not in wzor and "\n" not in wzor,
                "Nie znaleziono wzorca pierwszej lekcji w interfejsie")
        report["fokus_pola_pisania"] = focus(frame) == edit
        # Menu Sprawdz mowe: rzeczywisty handler aplikacji. Bez odsluchu,
        # w raporcie osobno odroznij potwierdzony przekaz od braku potwierdzenia.
        win32gui.PostMessage(frame, win32con.WM_COMMAND, 9044, 0)
        try:
            odpowiedz = wait(lambda: next((label(h) for h in readonly
                if any(z in label(h) for z in ("Próba mowy.", "Nie udało się przekazać komunikatu",
                                                "Mówienie komunikatów jest wyłączone"))), None),
                "odpowiedz z menu Sprawdz mowe", 8)
            report["proba_mowy_aplikacji"] = ("przekaz potwierdzony" if
                odpowiedz.startswith("Próba mowy.") else odpowiedz)
        except AssertionError:
            report["proba_mowy_aplikacji"] = "niepotwierdzony"
        przed = len(load_history(data))
        msg(edit, win32con.WM_CHAR, ord("x" if wzor[0] != "x" else "z"), 1)
        wait(lambda: label(edit) != "", "wpisanie blednego znaku")
        wait(lambda: any("błąd" in label(h).lower() for h in readonly), "komunikat o bledzie")
        msg(edit, win32con.WM_CHAR, 8, 1)
        wait(lambda: label(edit) == "", "Backspace usuwa bledny znak")
        for znak in wzor:
            msg(edit, win32con.WM_CHAR, ord(znak), 1)
            time.sleep(.025)
        wait(lambda: label(edit) == wzor, "pelny tekst lekcji")
        wpis = wait(lambda: load_history(data)[-1] if len(load_history(data)) > przed else None,
                    "zapis ukonczonej lekcji w historii")
        require(wpis["znaki"] == len(wzor) and not wpis.get("wklejony"),
                "Niepoprawny zapis pojedynczych znakow")
        report["lekcja"] = {"znaki": wpis["znaki"], "bledy": wpis["bledy"],
                           "celnosc": wpis["celnosc"], "historia": "zapisana"}
        if duplicate:
            drugi = subprocess.Popen([str(exe)], cwd=exe.parent, env=env)
            try:
                require(drugi.wait(timeout=30) == 0 and p.poll() is None,
                        "Druga instancja nie zakonczyla sie lub zamknela pierwsza")
                report["druga_instancja"] = "zaliczony"
            finally:
                stop(drugi)
        close_app(p, exe, frame)
        return load_history(data)
    finally:
        stop(p)


def reopen(exe, env, data, historia):
    p, start, seconds = run_app(exe, env)
    try:
        require(load_history(data) == historia, "Historia zmienila sie po ponownym uruchomieniu")
        frame = dismiss(start, exe)
        close_app(p, exe, frame)
        return seconds
    finally:
        stop(p)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify(folder, run_id):
    manifests = {}
    for line in (folder / "SHA256SUMS.txt").read_text(encoding="ascii").splitlines():
        sha, name = line.split("  ", 1)
        require(Path(name).name == name and name not in manifests, "Niedozwolona nazwa")
        require(digest(folder / name) == sha.lower(), "Niezgodna suma: " + name)
        manifests[name] = sha.lower()
    require(len(manifests) >= 6, "Niepelna lista sum")
    info = json.loads((folder / "raport-wydania.json").read_text(encoding="utf-8"))
    require(str(info["run_id"]) == str(run_id), "Raport pochodzi z innego przebiegu")
    return info


def unpack(folder, work):
    base = work / "portable"
    with zipfile.ZipFile(folder / "NaukaPisania-Windows-x64.zip") as z:
        for i in z.infolist():
            p = (base / i.filename).resolve()
            require(p.is_relative_to(base.resolve()), "Niedozwolona sciezka ZIP")
        z.extractall(base)
    return base / "NaukaPisania" / "NaukaPisania.exe"


def zainstaluj(instalator, env, *opcje):
    subprocess.run([str(instalator), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART",
                    *opcje], env=env, check=True, timeout=90)


def setup(folder, target, env):
    zainstaluj(folder / "NaukaPisania-Setup-x64.exe", env, "/NOICONS", "/DIR=" + str(target))
    require((target / "NaukaPisania.exe").is_file(), "Brak zainstalowanego EXE")


def odinstaluj(target, env):
    un = next(target.glob("unins*.exe"))
    subprocess.run([str(un), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"],
                   env=env, check=True, timeout=90)
    wait(lambda: not (target / "NaukaPisania.exe").exists(), "odinstalowanie EXE", 30)


def skroty(nazwa):
    """Pliki .lnk o tej nazwie w menu Start i na pulpicie."""
    foldery = win32com.client.Dispatch("WScript.Shell").SpecialFolders
    return [p for f in ("Programs", "Desktop") for p in Path(foldery(f)).rglob(nazwa + ".lnk")]


def aktualizacja(wersja, stary, folder, work, sha, report):
    """Nowa wersja na wydanej starej: zostaja postepy i skroty pod dzisiejsza nazwa."""
    env = dict(os.environ, APPDATA=str(work / ("appdata-z-" + wersja)))
    Path(env["APPDATA"]).mkdir()
    data = Path(env["APPDATA"]) / "NaukaPisaniaPubliczna"
    target = work / ("aktualizacja-z-" + wersja)
    exe = target / "NaukaPisania.exe"
    zainstaluj(stary, env, "/TASKS=desktopicon", "/DIR=" + str(target))
    dawny_skrot = "Nauka pisania NVDA test" if wersja == "1.0.0" else "Nauka pisania"
    require(len(skroty(dawny_skrot)) == 2, "Brak skrotow wersji " + wersja)
    require(digest(exe) != sha, "To nie jest starsza wersja")
    historia = exercise(exe, env, data, report)
    # Bez /DIR i /TASKS: instalator ma sam przejac folder i wybor skrotu.
    zainstaluj(folder / "NaukaPisania-Setup-x64.exe", env)
    require(digest(exe) == sha, "Aktualizacja nie podmienila programu")
    require(not skroty("Nauka pisania NVDA test"), "Zostaly stare skroty")
    require(len(skroty("Nauka pisania")) == 2, "Brak nowych skrotow")
    report["skroty"] = "zaliczony"
    report["start_po_aktualizacji_s"] = reopen(exe, env, data, historia)
    odinstaluj(target, env)
    wait(lambda: not skroty("Nauka pisania"), "usuniecie skrotow", 30)
    require(load_history(data) == historia, "Aktualizacja zmienila historie")
    report["dane"] = "zachowane"


def main():
    require(os.environ.get("GITHUB_ACTIONS") == "true", "Uruchamiaj tylko na jednorazowym CI")
    folder, work, run_id = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3]
    work.mkdir(parents=True, exist_ok=False)
    report = {"run_id_pakietu": run_id, "system": platform.platform(),
              "fizyczne_NVDA_i_brajl": "nie testowano",
              "status": "niezaliczony"}
    try:
        info = verify(folder, run_id)
        report["commit_pakietu"] = info["commit"]
        report["wersja"] = info["wersja"]
        report["sha256"] = "zaliczony"
        exe = unpack(folder, work)
        require(digest(exe) == info["pliki"]["NaukaPisania.exe"]["sha256"], "Niezgodny EXE portable")
        require((exe.parent / "nvdaControllerClient.dll").is_file(), "Brak DLL NVDA")
        env = dict(os.environ, APPDATA=str(work / "appdata-portable"))
        Path(env["APPDATA"]).mkdir()
        lib = ctypes.WinDLL(str(exe.parent / "nvdaControllerClient.dll"))
        report["nvda_testIfRunning_kod"] = int(lib.nvdaController_testIfRunning())
        voice = win32com.client.Dispatch("SAPI.SpVoice")
        report["sapi_liczba_glosow"] = int(voice.GetVoices().Count)
        require(report["sapi_liczba_glosow"] > 0, "Brak glosow SAPI")
        report["sapi_zastrzezenie"] = "COM i lista glosow; nie oceniano odsluchu"
        portable = report["portable"] = {}
        historia = exercise(exe, env, exe.parent, portable, duplicate=True)
        portable["ponowne_uruchomienie_s"] = reopen(exe, env, exe.parent, historia)
        target = work / "installed"
        installed_env = dict(os.environ, APPDATA=str(work / "appdata-installed"))
        Path(installed_env["APPDATA"]).mkdir()
        setup(folder, target, installed_env)
        installed_exe = target / "NaukaPisania.exe"
        require(digest(installed_exe) == digest(exe), "Instalator zawiera inny EXE")
        data = Path(installed_env["APPDATA"]) / "NaukaPisaniaPubliczna"
        installed = report["installed"] = {}
        historia = exercise(installed_exe, installed_env, data, installed)
        require(not (target / "wyniki.jsonl").exists(), "Instalator nie izoluje historii w APPDATA")
        setup(folder, target, installed_env)
        installed["ponowienie_instalacji_s"] = reopen(installed_exe, installed_env, data, historia)
        odinstaluj(target, installed_env)
        require(load_history(data) == historia, "Odinstalowanie usunelo lub zmienilo historie")
        installed["dane_po_deinstalacji"] = "zachowane"
        require(len(sys.argv) > 4, "Brak starszych wersji do proby aktualizacji")
        for argument in sys.argv[4:]:
            wersja, stary = argument.split("=", 1)
            wynik = report["aktualizacja_z_" + wersja.replace(".", "_")] = {}
            aktualizacja(wersja, Path(stary).resolve(), folder, work, digest(exe), wynik)
        report["status"] = "zaliczony"
    except Exception as e:
        report["blad"] = str(e)
        raise
    finally:
        p = work / "wynik-e2e.json"
        p.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
