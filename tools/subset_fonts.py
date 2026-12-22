#!/usr/bin/env python3
"""Rebuild the self-hosted Noto Serif TC subset used by the static site."""

from pathlib import Path
import subprocess
import sys
import urllib.request

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont


ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = ROOT / "assets" / "fonts"
SOURCE_URL = "https://github.com/google/fonts/raw/main/ofl/notoseriftc/NotoSerifTC%5Bwght%5D.ttf"
LICENSE_URL = "https://github.com/google/fonts/raw/main/ofl/notoseriftc/OFL.txt"


def collect_chars() -> str:
    chars = set(chr(c) for c in range(32, 127))
    paths = list(ROOT.glob("**/*.html")) + [
        ROOT / "data" / "catalog_all_seasons.json",
        ROOT / "data" / "story_guides.json",
        ROOT / "llms.txt",
        ROOT / "llms-full.txt",
    ]
    for path in paths:
        if path.is_file():
            chars.update(path.read_text(encoding="utf-8"))
    return "".join(sorted(c for c in chars if c.isprintable()))


def main() -> int:
    FONT_DIR.mkdir(parents=True, exist_ok=True)
    source = FONT_DIR / "NotoSerifTC-VF.ttf"
    ranged = FONT_DIR / "NotoSerifTC-400-700.ttf"
    charset = FONT_DIR / "chars.txt"
    output = FONT_DIR / "noto-serif-tc.woff2"

    urllib.request.urlretrieve(SOURCE_URL, source)
    urllib.request.urlretrieve(LICENSE_URL, FONT_DIR / "OFL.txt")
    charset.write_text(collect_chars(), encoding="utf-8")

    font = TTFont(source)
    instantiateVariableFont(font, {"wght": (400, 700)}, inplace=False).save(ranged)
    subprocess.check_call([
        sys.executable, "-m", "fontTools.subset", str(ranged),
        f"--text-file={charset}",
        "--flavor=woff2",
        f"--output-file={output}",
    ])

    source.unlink(missing_ok=True)
    ranged.unlink(missing_ok=True)
    charset.unlink(missing_ok=True)
    print(f"Wrote {output} ({output.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
