"""Przygotowuje publiczny wariant z oficjalnym, zewnętrznym DLL NVDA."""
import hashlib
from pathlib import Path, PurePosixPath
import shutil
import struct
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import licencje_wydania
import wydanie

SDK = "2026.3.3"
SDK_SHA256 = "b15fc9eb7b17a27a52f4b5999d6e116ed7a7299aff5370ee275b2cc99191fd4f"
DLL_SHA256 = "7bb40ece6935f938e8ef29071dc615c43e0d68b149a2b23268bee7a3e9805767"
LICENSE_SHA256 = "36b6d3fa47916943fd5fec313c584784946047ec1337a78b440e5992cb595f89"


def nvda(archiwum, dist):
    dist = Path(dist)
    if hashlib.sha256(Path(archiwum).read_bytes()).hexdigest() != SDK_SHA256:
        raise ValueError("Niezgodna suma SDK")
    with zipfile.ZipFile(archiwum) as z:
        def pasuje(n):
            return [x.lower() for x in PurePosixPath(n).parts[-2:]] == ["x64", "nvdacontrollerclient.dll"]
        files = [n for n in z.namelist() if pasuje(n)]
        if len(files) != 1:
            raise ValueError("Brak jednoznacznego x64 NVDA Controller Client")
        data = z.read(files[0])
        offset = struct.unpack_from("<I", data, 0x3c)[0]
        if data[:2] != b"MZ" or data[offset:offset+4] != b"PE\0\0" or struct.unpack_from("<H",data,offset+4)[0] != 0x8664:
            raise ValueError("Niepoprawna architektura NVDA DLL")
    if hashlib.sha256(data).hexdigest() != DLL_SHA256:
        raise ValueError("Niezgodna suma DLL")
    (dist / "nvdaControllerClient.dll").write_bytes(data)
    info = "NVDA Controller Client x64, " + SDK + "\n"
    info += "SDK SHA-256: " + hashlib.sha256(Path(archiwum).read_bytes()).hexdigest() + "\n"
    info += "DLL SHA-256: " + hashlib.sha256(data).hexdigest() + "\n"
    (dist / "licencje" / "NVDA-SHA256.txt").write_text(info, encoding="utf-8")
    print(info)


def pakiet(dist):
    dist = Path(dist)
    out = dist / "NaukaPisania-Publiczna-TEST.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name in ("NaukaPisania.exe", "nvdaControllerClient.dll", "PODRECZNIK.html", "CO-NOWEGO.html"):
            z.write(dist / name, "NaukaPisania/" + name)
        for f in sorted((dist / "licencje").rglob("*")):
            if f.is_file():
                z.write(f, "NaukaPisania/licencje/" + f.relative_to(dist / "licencje").as_posix())
    return out


def main():
    sdk, license = map(Path, sys.argv[1:3])
    dist = ROOT / "dist-publiczne"
    licencje_wydania.zbierz(dist / "licencje", ROOT)
    shutil.copyfile(ROOT / "store" / "PRAWA-PUBLICZNE.md", dist / "licencje" / "THIRD_PARTY_NOTICES.md")
    if hashlib.sha256(license.read_bytes()).hexdigest() != LICENSE_SHA256 or "GNU LESSER GENERAL PUBLIC LICENSE" not in license.read_text("utf-8").upper():
        raise ValueError("Niepoprawna licencja SDK")
    shutil.copyfile(license, dist / "licencje" / "NVDA-LGPL-2.1.txt")
    nvda(sdk, dist)
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--log-level", "WARN",
                    "--distpath", str(dist), "--workpath", "build-publiczne",
                    "NaukaPisaniaPubliczna.spec"], cwd=ROOT, check=True)
    for t in (ROOT / "PODRECZNIK.md", ROOT / "CO-NOWEGO.md"):
        (dist / (t.stem + ".html")).write_text(wydanie.na_html(t.read_text("utf-8-sig")), encoding="utf-8")
    pakiet(dist)


if __name__ == "__main__":
    main()
