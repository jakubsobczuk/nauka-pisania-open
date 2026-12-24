"""Test oficjalnego NVDA na jednorazowym runnerze, bez oceny odsluchu/brajla."""
import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from test_pakietu_e2e import (exercise, require, stop, unpack, verify, wait, digest,
                             run_app, dismiss, close_app)

EXPECTED = "30825468ff67afa161c7be0ba28560faa5a93a16a99f7e374a0f966612aeeb8e"
MARKER = "NaukaPisania test kontrolera NVDA E2E 2026"


def lines(path):
    if path.exists():
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    return []


def spoken(path, predicate):
    return any("Speaking" in s and predicate(s) for s in lines(path))


def main():
    require(os.environ.get("GITHUB_ACTIONS") == "true", "Wymagany jednorazowy runner CI")
    installer, folder, work = (Path(sys.argv[i]).resolve() for i in range(1, 4))
    # run_id nie jest sciezka.
    run_id = sys.argv[4]
    work.mkdir(parents=True, exist_ok=False)
    report = {"run_id_pakietu": run_id, "nvda": "2026.3.3",
              "status": "niezaliczony", "monitor_brajlowski": "nie testowano",
              "odsluch_mowy": "nie testowano"}
    process = None
    nvda = None
    try:
        require(digest(installer) == EXPECTED, "Niezgodny hash oficjalnego NVDA")
        report["sha256_nvda"] = "zaliczony"
        info = verify(folder, run_id)
        report["commit_pakietu"] = info["commit"]
        exe = unpack(folder, work)
        require(digest(exe) == info["pliki"]["NaukaPisania.exe"]["sha256"], "Niezgodny EXE")
        dll = ctypes.WinDLL(str(exe.parent / "nvdaControllerClient.dll"))
        for name, args in (("nvdaController_testIfRunning", []),
                           ("nvdaController_speakText", [ctypes.c_wchar_p]),
                           ("nvdaController_brailleMessage", [ctypes.c_wchar_p])):
            f = getattr(dll, name)
            f.argtypes = args
            f.restype = ctypes.c_long
        require(dll.nvdaController_testIfRunning() != 0, "Inne NVDA juz dziala; nie zmieniamy jego stanu")
        portable = work / "nvda-portable"
        config = work / "nvda-config"
        config.mkdir()
        subprocess.run([str(installer), "--create-portable-silent",
                        "--portable-path=" + str(portable), "--minimal",
                        "--disable-addons", "--config-path=" + str(config)], check=True, timeout=180)
        nvda = portable / "nvda.exe"
        require(nvda.is_file(), "Brak przenosnego NVDA po utworzeniu kopii")
        log = work / "nvda-test.log"
        process = subprocess.Popen([str(nvda), "--minimal", "--disable-addons",
                                    "--config-path=" + str(config), "--log-level=12",
                                    "--log-file=" + str(log)], cwd=portable)
        wait(lambda: dll.nvdaController_testIfRunning() == 0, "uruchomienie rzeczywistego NVDA", 60)
        report["nvda_rpc"] = "zaliczony"
        # Sam serwer RPC moze juz odpowiadac, zanim NVDA zarejestruje
        # callback mowy. Oczekuj na udokumentowany wpis konca startu.
        wait(lambda: any("NVDA initialized" in s for s in lines(log)),
             "pelna inicjalizacja NVDA", 60)
        report["nvda_inicjalizacja"] = "zaliczony"
        env = dict(os.environ, APPDATA=str(work / "appdata-nvda-test"))
        Path(env["APPDATA"]).mkdir()
        p, start, _ = run_app(exe, env)
        try:
            frame = dismiss(start, exe)
            # Marker wyłącznie w kontekście testowanej aplikacji.
            time.sleep(1)
            kod_mowy = int(dll.nvdaController_speakText(MARKER))
            report["speakText_kod"] = kod_mowy
            require(kod_mowy == 0, "NVDA odrzucilo polecenie mowy: " + str(kod_mowy))
            wait(lambda: spoken(log, lambda s: MARKER in s), "marker mowy w logu NVDA", 20)
            report["marker_mowy"] = "potwierdzony w logu prawdziwego NVDA"
            kod = dll.nvdaController_brailleMessage("Test komunikatu brajlowskiego")
            report["brailleMessage_kod"] = int(kod)
            close_app(p, exe, frame)
        finally:
            stop(p)
        report["lekcja_z_nvda"] = {}
        exercise(exe, env, exe.parent, report["lekcja_z_nvda"])
        wait(lambda: spoken(log, lambda s: ("Lekcja ukończona" in s or "Koniec. Celność" in s)),
             "komunikat ukonczenia lekcji w logu NVDA", 20)
        report["komunikat_lekcji_w_nvda"] = "potwierdzony"
        require(kod == 0, "NVDA odrzucilo polecenie brailleMessage")
        report["status"] = "zaliczony"
    except Exception as e:
        report["blad"] = str(e)
        raise
    finally:
        if process is not None:
            # Tylko instancja utworzona na jednorazowym runnerze.
            try:
                subprocess.run([str(nvda), "--quit"], cwd=nvda.parent,
                               timeout=15, check=False)
                process.wait(timeout=15)
            except (OSError, subprocess.TimeoutExpired):
                stop(process)
        (work / "wynik-nvda.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                              encoding="utf-8")
        print(json.dumps(report, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
