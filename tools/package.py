"""Create both standalone TTFs, the offline ZIP and checksums under dist/."""

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build import RELEASE, STYLES

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "dist"


def package():
    subprocess.run([sys.executable, "-X", "utf8", ROOT / "tools" / "test_font.py"], check=True)
    OUTPUT.mkdir(exist_ok=True)
    fonts = [OUTPUT / f"TamilTerminalMono-{style}.ttf" for style in STYLES]
    for font in fonts:
        shutil.copyfile(ROOT / "fonts" / font.name, font)
    bundle = OUTPUT / f"TamilTerminalMono-{RELEASE}.zip"
    files = [*fonts, ROOT / "Preview.html", ROOT / "INSTALL.txt", ROOT / "OFL.txt"]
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
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n"
        for path in (*fonts, bundle)
    )
    (OUTPUT / "SHA256SUMS.txt").write_text(checksums, encoding="ascii", newline="\n")
    print(checksums, end="")


if __name__ == "__main__":
    package()
