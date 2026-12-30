"""Build the website of Goussier from this folder and the fonts.

    python3 webwebsite/build.py FOLDER                  build the website into a folder
    python3 webwebsite/build.py --libertinus FOLDER     take the letters for the comparison from the fonts
                                                  of Libertinus 7.051 in a folder
"""

import io
import re
import shutil
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from html.parser import HTMLParser
from pathlib import Path

from fontTools import subset
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent
FONTS = ROOT / "fonts"

# The name of each style in the files, its weight, and its slope in the style sheet
STYLES = {
    "Regular": (400, "normal"),
    "Italic": (400, "italic"),
    "Semibold": (600, "normal"),
    "SemiboldItalic": (600, "italic"),
    "Bold": (700, "normal"),
    "BoldItalic": (700, "italic"),
}

# Latin letters, punctuation, and signs. The browser gets the other part only for other letters.
LATIN = [(0x20, 0x7E), (0xA0, 0x17F), (0x2010, 0x2044), (0x20AC, 0x20AC), (0x2116, 0x2122)]

COPIES = ("site.js", "plate.webp", "plate-small.webp", "line.webp", "preview.png")


class Comparison(HTMLParser):
    """Collect the text that the page shows in Libertinus Serif."""

    def __init__(self):
        super().__init__()
        self.inside = False
        self.text = ""

    def handle_starttag(self, tag, attributes):
        if tag == "td":
            self.inside = dict(attributes).get("class") == "old"

    def handle_data(self, data):
        if self.inside:
            self.text += data


def ranges(codepoints):
    """Join code points to ranges, in the form of a style sheet."""
    result = []
    for point in sorted(codepoints):
        if result and point == result[-1][1] + 1:
            result[-1][1] = point
        else:
            result.append([point, point])
    return ", ".join(f"U+{a:X}" if a == b else f"U+{a:X}-{b:X}" for a, b in result)


def write_part(source, codepoints, target):
    """Write a web font that has only some characters, with all their features."""
    options = subset.Options(flavor="woff2", layout_features=["*"], name_IDs=["*"], notdef_outline=True)
    font = subset.load_font(source, options)
    part = subset.Subsetter(options)
    part.populate(unicodes=codepoints)
    part.subset(font)
    subset.save_font(font, target, options)


def web_fonts(output, pool):
    """Write the web fonts, and give back their rules for the style sheet."""
    rules, parts = [], []
    latin = {point for first, last in LATIN for point in range(first, last + 1)}
    for style, (weight, slope) in STYLES.items():
        source = FONTS / f"Goussier-{style}.otf"
        points = set(TTFont(source).getBestCmap())
        for name, part in (("latin", points & latin), ("more", points - latin)):
            parts.append(pool.submit(write_part, source, part, output / f"{style}-{name}.woff2"))
            rules.append(face("Goussier", f"{style}-{name}", weight, slope, f"    unicode-range: {ranges(part)};\n"))
    for part in parts:
        part.result()
    for path in sorted((SITE / "libertinus").glob("*.woff2")):
        shutil.copy(path, output / f"Libertinus-{path.name}")
        rules.append(face("Libertinus", f"Libertinus-{path.stem}", *STYLES[path.stem]))
    return "\n".join(rules)


def face(family, file, weight, slope, more=""):
    return (
        f"@font-face {{\n    font-family: {family};\n    font-style: {slope};\n    font-weight: {weight};\n"
        f"    font-display: swap;\n    src: url(fonts/{file}.woff2) format(\"woff2\");\n{more}}}\n"
    )


def web_font(path):
    """Give back a font in the form for websites."""
    font, data = TTFont(path), io.BytesIO()
    font.flavor = "woff2"
    font.save(data)
    return data.getvalue()


def write_download(version, output, pool):
    """Write the archive with the fonts for a computer, the fonts for websites, and the license."""
    paths = [FONTS / f"Goussier-{style}.otf" for style in STYLES]
    name = f"Goussier-{version}"
    with zipfile.ZipFile(output / f"{name}.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        archive.write(ROOT / "OFL.txt", f"{name}/OFL.txt")
        for path in paths:
            archive.write(path, f"{name}/{path.name}")
        for path, data in zip(paths, pool.map(web_font, paths)):
            archive.writestr(f"{name}/web/{path.stem}.woff2", data)
    return output / f"{name}.zip"


def write_icon(target):
    """Draw the letter G of the bold style as the icon of the website."""
    font = TTFont(FONTS / "Goussier-Bold.otf")
    glyphs = font.getGlyphSet()
    path, bounds = SVGPathPen(glyphs), BoundsPen(glyphs)
    glyphs["G"].draw(path)
    glyphs["G"].draw(bounds)
    left, bottom, right, top = bounds.bounds
    size = max(right - left, top - bottom) + 40
    x, y = (left + right - size) / 2, -(bottom + top + size) / 2
    target.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x:g} {y:g} {size:g} {size:g}">'
        "<style>path{fill:#111214}@media(prefers-color-scheme:dark){path{fill:#dcdee3}}</style>"
        f'<path transform="scale(1 -1)" d="{path.getCommands()}"/></svg>\n'
    )


def build(output, pool):
    shutil.rmtree(output, ignore_errors=True)
    (output / "fonts").mkdir(parents=True)
    version = f"{TTFont(FONTS / 'Goussier-Regular.otf')['head'].fontRevision:.3f}"
    archive = write_download(version, output, pool)
    size = f"{archive.stat().st_size / 1e6:.1f} MB"

    page = (SITE / "index.html").read_text(encoding="utf-8")
    for name, value in {"{zip}": archive.name, "{version}": version, "{size}": size}.items():
        page = page.replace(name, value)
    (output / "index.html").write_text(page, encoding="utf-8")

    style = (SITE / "style.css").read_text(encoding="utf-8")
    (output / "style.css").write_text(style.replace("/*fonts*/", web_fonts(output / "fonts", pool)), encoding="utf-8")

    write_icon(output / "icon.svg")
    shutil.copy(ROOT / "OFL.txt", output)
    for name in COPIES:
        shutil.copy(SITE / name, output)


def take_libertinus(folder):
    """Take the letters of the comparison from the fonts of Libertinus."""
    page = Comparison()
    page.feed((SITE / "index.html").read_text(encoding="utf-8"))
    points = set(map(ord, re.sub(r"\s", " ", page.text)))
    target = SITE / "libertinus"
    target.mkdir(exist_ok=True)
    for style in ("Regular", "Italic", "SemiboldItalic", "Bold", "BoldItalic"):
        write_part(folder / f"LibertinusSerif-{style}.otf", points, target / f"{style}.woff2")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--libertinus":
        take_libertinus(Path(sys.argv[2]))
    elif len(sys.argv) == 2:
        with ProcessPoolExecutor() as workers:
            build(Path(sys.argv[1]).resolve(), workers)
    else:
        sys.exit(__doc__)
