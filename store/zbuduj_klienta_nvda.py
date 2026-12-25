"""Buduje bibliotekę NVDA (nvdaControllerClient.dll, x64) z dołączanych źródeł.

Archiwum kodu NVDA z wydania ma wystarczyć do zmiany i zbudowania biblioteki,
bo tego wymaga LGPL 2.1. GitHub Actions sprawdza to przy każdej zmianie tym
skryptem i porównuje wynik z oficjalnym plikiem. Program i tak dostaje tylko
oficjalny plik producenta.

Potrzebne jest Visual Studio 2022 lub nowsze z kompilatorem C++ i Windows SDK:

python store/zbuduj_klienta_nvda.py ARCHIWUM_ŹRÓDEŁ FOLDER_WYNIKU [SDK_ZIP]
"""
import ctypes
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile

DLL = "nvdaControllerClient.dll"
# Tylko te pliki. Gdyby brakowało jakiegoś, kompilacja by się nie udała.
# Żaden nie pochodzi z podmodułów, których archiwum GitHuba nie zawiera.
ZRODLA = (
    "nvdaHelper/client/client.cpp",
    "nvdaHelper/client/nvdaControllerClient.def",
    "nvdaHelper/common/winIPCUtils.cpp",
    "nvdaHelper/common/winIPCUtils.h",
    "nvdaHelper/interfaces/nvdaController/nvdaController.acf",
    "nvdaHelper/interfaces/nvdaController/nvdaController.idl",
    "nvdaHelper/nvda.rc.subst",
    "source/buildVersion.py",
)
# Opcje z nvdaHelper/archBuild_sconscript i client/sconscript dla x64.
DEFINICJE = ["/DUNICODE", "/D_CRT_SECURE_NO_DEPRECATE", "/DLOGLEVEL=15",
             "/D_WIN32_WINNT=_WIN32_WINNT_WIN10", "/DNOMINMAX", "/DNDEBUG"]
KOMPILUJ = ["cl", "/nologo", "/c", "/MT", "/O2", "/W3", "/WX", *DEFINICJE]


def wypakuj(archiwum, folder):
    """Kładzie potrzebne pliki w folderze, bez nazwy commitu na początku."""
    with zipfile.ZipFile(archiwum) as z:
        poczatek = z.namelist()[0].split("/")[0] + "/"
        for nazwa in ZRODLA:
            cel = folder / nazwa
            cel.parent.mkdir(parents=True, exist_ok=True)
            cel.write_bytes(z.read(poczatek + nazwa))


def zasob(szablon, wersja):
    """Zasób z numerem wersji, jak w sconstruct."""
    numery = re.findall(r"^version_(year|major|minor) = (\d+)", wersja, re.M)
    pola = {"version_" + nazwa: numer for nazwa, numer in numery}
    pola.update(version_build="0", publisher="unknown", productName="NVDA",
                version=".".join(numer for _, numer in numery),
                copyright="Copyright (C) NVDA Contributors")
    return re.sub(r"%(\w+)%", lambda m: pola[m.group(1)], szablon)


def srodowisko():
    """Zmienne środowiska kompilatora x64 z Visual Studio."""
    vswhere = Path(os.environ["ProgramFiles(x86)"],
                   "Microsoft Visual Studio/Installer/vswhere.exe")
    vs = subprocess.run(
        [str(vswhere), "-latest", "-products", "*", "-property", "installationPath",
         "-requires", "Microsoft.VisualStudio.Component.VC.Tools.x86.x64"],
        capture_output=True, text=True, check=True).stdout.strip()
    if not vs:
        raise SystemExit("Nie ma Visual Studio z kompilatorem C++.")
    ustaw = Path(vs, "VC/Auxiliary/Build/vcvars64.bat")
    wynik = subprocess.run('cmd /s /c ""{}" >nul && set"'.format(ustaw),
                           capture_output=True, text=True, errors="replace", check=True)
    return dict(linia.split("=", 1) for linia in wynik.stdout.splitlines() if "=" in linia)


def zbuduj(folder, env):
    """Zwraca ścieżkę biblioteki zbudowanej z plików w folderze."""
    zrodla, wynik = folder / "nvdaHelper", folder / "wynik"
    (wynik / "client").mkdir(parents=True)
    interfejs = zrodla / "interfaces/nvdaController/nvdaController"
    (wynik / "nvda.rc").write_text(zasob(
        (zrodla / "nvda.rc.subst").read_text("utf-8"),
        (folder / "source/buildVersion.py").read_text("utf-8")), "utf-8")
    for polecenie in (
            ["midl", "/nologo", "/x64", "/server", "none",
             "/prefix", "all", "nvdaController_",
             "/header", r"client\nvdaController.h", "/cstub", r"client\nvdaController_C.c",
             "/acf", str(interfejs) + ".acf", str(interfejs) + ".idl"],
            ["rc", "/nologo", "/fo", "nvda.res", "nvda.rc"],
            [*KOMPILUJ, "/std:c++20", "/permissive-", "/EHsc", "/I.", "/I" + str(zrodla),
             str(zrodla / "client/client.cpp"), str(zrodla / "common/winIPCUtils.cpp")],
            [*KOMPILUJ, "/I.", r"client\nvdaController_C.c"],
            ["link", "/nologo", "/dll", "/incremental:no", "/WX", "/release", "/OPT:REF",
             "/subsystem:windows,10.00", "/CETCOMPAT",
             "/def:" + str(zrodla / "client/nvdaControllerClient.def"), "/out:" + DLL,
             "client.obj", "winIPCUtils.obj", "nvdaController_C.obj", "nvda.res",
             "user32.lib", "rpcrt4.lib"]):
        print(" ".join(polecenie), flush=True)
        # shell=True, bo program trzeba znaleźć w PATH kompilatora.
        subprocess.run(polecenie, cwd=wynik, env=env, shell=True, check=True)
    return wynik / DLL


def opis(biblioteka, env):
    """Co biblioteka udostępnia, z czego korzysta i co mówi o NVDA."""
    def dumpbin(opcja, wzor):
        tekst = subprocess.run(["dumpbin", "/nologo", opcja, str(biblioteka)], env=env,
                               shell=True, capture_output=True, text=True,
                               errors="replace", check=True).stdout
        return sorted(re.findall(wzor, tekst, re.M | re.I))

    return {
        "funkcje": dumpbin("/exports", r"^ +\d+ +[0-9A-F]+ +[0-9A-F]{8} (\w+)"),
        "biblioteki systemowe": dumpbin("/dependents", r"^ +(\S+\.dll)\s*$"),
        "kod testIfRunning": ctypes.WinDLL(str(biblioteka)).nvdaController_testIfRunning(),
    }


def main():
    archiwum, folder = sys.argv[1], Path(sys.argv[2]).resolve()
    wypakuj(archiwum, folder)
    env = srodowisko()
    biblioteka = zbuduj(folder, env)
    zbudowana = opis(biblioteka, env)
    print("Zbudowana:", biblioteka, biblioteka.stat().st_size, "bajtów", zbudowana)
    if len(sys.argv) > 3:
        oficjalna = folder / "oficjalna" / DLL
        oficjalna.parent.mkdir()
        with zipfile.ZipFile(sys.argv[3]) as z:
            oficjalna.write_bytes(z.read(next(
                n for n in z.namelist() if n.lower().endswith("x64/" + DLL.lower()))))
        wzorzec = opis(oficjalna, env)
        print("Oficjalna:", oficjalna.stat().st_size, "bajtów", wzorzec)
        if not wzorzec["funkcje"] or zbudowana != wzorzec:
            raise SystemExit("Zbudowana biblioteka różni się od oficjalnej.")
        print("Archiwum źródeł wystarcza: zbudowana biblioteka ma te same funkcje, "
              "te same zależności i tak samo odpowiada.")


if __name__ == "__main__":
    main()
