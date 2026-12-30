"""Build the fonts of Goussier from the sources of Libertinus and the patches.

    python3 build.py            build the fonts into the folder "fonts"
    python3 build.py FOLDER     build the fonts into another folder

The sources stay in "build/source". The script makes this folder again for each build.
"""

import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

VERSION = "0.100"
DATE = 1798588800  # 30 December 2026, the time in the fonts, so that each build is the same

UPSTREAM = "https://github.com/alerque/libertinus.git"
TAG = "v7.051"
COMMIT = "9c31f8b436b8ea33dccffbca3972a88d5ff75b0f"

STYLES = ("Regular", "Italic", "Semibold", "SemiboldItalic", "Bold", "BoldItalic")

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "build" / "source"
STEPS = ROOT / "build" / "steps"


def run(*command, folder=ROOT):
    """Run a program, and show its output only if it fails."""
    result = subprocess.run(
        [str(part) for part in command],
        cwd=folder,
        env=os.environ | {"SOURCE_DATE_EPOCH": str(DATE)},
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    if result.returncode != 0:
        sys.exit(f"{command[0]} failed:\n{result.stdout}")
    return result.stdout.strip()


def get_source():
    """Get the sources of Libertinus, and apply the patches."""
    shutil.rmtree(SOURCE, ignore_errors=True)
    run("git", "clone", "--quiet", "--depth", "1", "--branch", TAG, UPSTREAM, SOURCE)
    commit = run("git", "rev-parse", "HEAD", folder=SOURCE)
    if commit != COMMIT:
        sys.exit(f"The tag {TAG} is at {commit}, but the patches are for {COMMIT}.")
    for patch in sorted((ROOT / "patches").glob("*.patch")):
        run("git", "apply", "--index", patch, folder=SOURCE)


def set_version(path):
    """Write the version of Goussier into a font."""
    from fontTools.ttLib import TTFont

    font = TTFont(path)
    font["head"].fontRevision = float(VERSION)
    font["CFF "].cff.topDictIndex[0].version = VERSION
    names = font["name"]
    postscript = names.getDebugName(6)
    for record in list(names.names):
        text = {3: f"{VERSION};{postscript}", 5: f"Version {VERSION}"}.get(record.nameID)
        if text:
            names.setName(text, record.nameID, record.platformID, record.platEncID, record.langID)
    font.save(path)


def build(style, output):
    """Build one style: draw it, add the hints for screens, and make the file small."""
    drawn, hinted = STEPS / f"{style}-drawn.otf", STEPS / f"{style}-hinted.otf"
    font = output / f"Goussier-{style}.otf"
    run(
        sys.executable, "tools/build.py",
        "--input", f"sources/LibertinusSerif-{style}.sfd",
        "--output", drawn,
        "--feature-file", "sources/features/gsub.fea",
        folder=SOURCE,
    )
    run(Path(sys.executable).with_name("psautohint"), "-o", hinted, drawn)
    run(sys.executable, "-m", "cffsubr", "-o", font, hinted)
    run(sys.executable, "-c", f"import build; build.set_version({str(font)!r})")


def main():
    output = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "fonts").resolve()
    output.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(STEPS, ignore_errors=True)
    STEPS.mkdir(parents=True)
    get_source()
    with ThreadPoolExecutor() as pool:
        for _ in pool.map(lambda style: build(style, output), STYLES):
            pass
    print(f"{len(STYLES)} fonts are in {output}")


if __name__ == "__main__":
    main()
