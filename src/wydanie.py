"""Funkcje tworzenia ZIP i dostępnego podręcznika HTML."""
import logging
import os
import zipfile
from pathlib import Path

import logika
from podrecznik import na_html


_logger = logging.getLogger(__name__)


def zloz(exe, teksty, cel, licencje=None):
    """Zip z folderem NaukaPisania: exe i strona z każdego pliku .md."""
    strony = {Path(t).stem: na_html(Path(t).read_text(encoding="utf-8-sig"))
              for t in teksty}
    cel = Path(cel)
    tymczasowy = cel.with_name(cel.name + ".tmp")
    try:
        with zipfile.ZipFile(tymczasowy, "w", zipfile.ZIP_DEFLATED) as paczka:
            paczka.write(exe, "NaukaPisania/NaukaPisania.exe")
            for nazwa, strona in strony.items():
                paczka.writestr("NaukaPisania/{}.html".format(nazwa), strona)
            if licencje is not None:
                for plik in sorted(Path(licencje).rglob("*")):
                    if plik.is_file():
                        paczka.write(plik, "NaukaPisania/licencje/" + plik.relative_to(licencje).as_posix())
        if not logika.fsync_sciezki(tymczasowy):  # Z4: dane na dysku przed replace
            _logger.warning("fsync nie powiódł się (%s); podmieniam plik "
                            "mimo to (H1).", tymczasowy)
        os.replace(tymczasowy, cel)
    finally:
        tymczasowy.unlink(missing_ok=True)
    return cel


