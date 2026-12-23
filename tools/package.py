"""Create the standalone TTF, offline ZIP and checksums under dist/."""

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "dist"
FONT = ROOT / "fonts" / "TamilTerminalMono-Regular.ttf"


def package():
    subprocess.run([sys.executable, "-X", "utf8", ROOT / "tools" / "test_font.py"], check=True)
    OUTPUT.mkdir(exist_ok=True)
    ttf = OUTPUT / FONT.name
    shutil.copyfile(FONT, ttf)
    bundle = OUTPUT / "TamilTerminalMono-1.0.0.zip"
    files = [ttf, ROOT / "INSTALL.txt", ROOT / "OFL.txt"]
    with ZipFile(bundle, "w") as archive:
        for path in files:
            info = ZipInfo(path.name, date_time=(2026, 12, 23, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(bundle) as archive:
        for path in files:
            if archive.read(path.name) != path.read_bytes():
                raise ValueError(f"Invalid ZIP member: {path.name}")
    checksums = "".join(
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n" for path in (ttf, bundle)
    )
    (OUTPUT / "SHA256SUMS.txt").write_text(checksums, encoding="ascii", newline="\n")
    print(checksums, end="")


if __name__ == "__main__":
    package()
