import hashlib
from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import raport_wydania as r


def poprawny():
    return {"ok": True, "wariant_publiczny": True, "sapi": True,
            "podrecznik": True, "wersja": r.WERSJA_PUBLICZNA,
            "nvda_dll": ["nvdaControllerClient.dll"], "lekcje": 582}


def test_poprawna_diagnostyka():
    r.sprawdz_diagnostyke(poprawny(), 582)


@pytest.mark.parametrize("pole,wartosc", [
    ("ok", False), ("wariant_publiczny", False), ("sapi", False),
    ("podrecznik", False), ("wersja", "0.0.0"), ("nvda_dll", []),
    ("lekcje", 581),
])
def test_niepoprawna_diagnostyka(pole, wartosc):
    dane = poprawny()
    dane[pole] = wartosc
    with pytest.raises(ValueError):
        r.sprawdz_diagnostyke(dane, 582)


def test_manifest_nie_obejmuje_prywatnych_plikow(tmp_path):
    for nazwa in r.PLIKI:
        (tmp_path / nazwa).write_bytes(b"test")
    (tmp_path / "wyniki.json").write_text("prywatne")
    spis = r.spis_plikow(tmp_path)
    assert set(spis) == set(r.PLIKI)
    assert spis["NaukaPisania.exe"] == {
        "bajty": 4, "sha256": hashlib.sha256(b"test").hexdigest()
    }


def test_brak_pliku_blokuje_raport(tmp_path):
    with pytest.raises(FileNotFoundError):
        r.spis_plikow(tmp_path)


def test_raport_utf8_i_konsola_windows(tmp_path, monkeypatch):
    import io
    import json
    for nazwa in r.PLIKI:
        (tmp_path / nazwa).write_bytes(b"test")
    monkeypatch.setattr(r, "zmierz", lambda *a: [1.0, 1.1, 1.2])
    bufor = io.BytesIO()
    konsola = io.TextIOWrapper(bufor, encoding="cp1252")
    with monkeypatch.context() as m:
        m.setattr(sys, "stdout", konsola)
        r.main(tmp_path)
        konsola.flush()
    plik = json.loads((tmp_path / "raport-wydania.json").read_text(encoding="utf-8"))
    log = json.loads(bufor.getvalue().decode("cp1252"))
    assert plik == log
    assert "pojawienia się" in plik["diagnostyka_exe"]["zakres"]
