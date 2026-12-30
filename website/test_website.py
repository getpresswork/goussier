"""Test the website: its links, its letters, its web fonts, and its download.

    WEBSITE=build/website python3 -m unittest discover -s website
"""

import os
import re
import unittest
import zipfile
from html.parser import HTMLParser
from pathlib import Path

import uharfbuzz
from fontTools.ttLib import TTFont

WEBSITE = Path(os.environ["WEBSITE"])
FONTS = Path(__file__).resolve().parent.parent / "fonts"
STYLES = ("Regular", "Italic", "Semibold", "SemiboldItalic", "Bold", "BoldItalic")


class Page(HTMLParser):
    """Collect the addresses, the anchors, and the text of each style."""

    EMPTY = {"meta", "link", "img", "br", "input"}

    def __init__(self):
        super().__init__()
        self.loaded, self.links, self.anchors, self.open = [], [], set(), []
        self.goussier, self.libertinus = {}, {}
        self.feed((WEBSITE / "index.html").read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attributes):
        attributes = dict(attributes)
        self.anchors.add(attributes.get("id"))
        if tag == "a":
            self.links.append(attributes["href"])
        for name in ("src", "srcset", "href"):
            if tag in ("link", "img", "script") and name in attributes:
                self.loaded += [part.split()[0] for part in attributes[name].split(",")]
        if tag not in self.EMPTY:
            self.open.append((tag, set(attributes.get("class", "").split())))

    def handle_endtag(self, tag):
        name, _ = self.open.pop()
        assert name == tag, f"</{tag}> closes <{name}>"

    def handle_data(self, text):
        tags = {tag for tag, _ in self.open}
        classes = set().union(*(names for _, names in self.open), set())
        if "body" not in tags or tags & {"code", "script"}:
            return
        if "th" in tags:
            classes = set()
        weight = "Semibold" if "semibold" in classes else "Bold" if "bold" in classes else ""
        slope = "Italic" if "italic" in classes or tags & {"em", "cite"} else ""
        fonts = self.libertinus if "old" in classes else self.goussier
        fonts.setdefault(weight + slope or "Regular", set()).update(text.replace("\n", " "))


def characters(path):
    return set(map(chr, TTFont(path).getBestCmap()))


def width(data, text):
    font = uharfbuzz.Font(uharfbuzz.Face(data))
    buffer = uharfbuzz.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    uharfbuzz.shape(font, buffer)
    return sum(position.x_advance for position in buffer.glyph_positions)


def web_font(name):
    font = TTFont(WEBSITE / "fonts" / f"{name}.woff2")
    font.flavor = None
    path = WEBSITE.parent / f"{name}.otf"
    font.save(path)
    data = path.read_bytes()
    path.unlink()
    return data


class Website(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = Page()
        cls.style = (WEBSITE / "style.css").read_text(encoding="utf-8")

    def test_each_file_of_the_page_is_there(self):
        files = [link for link in self.page.links if not link.startswith(("https:", "#"))]
        files += [address for address in self.page.loaded if not address.startswith("https:")]
        files += re.findall(r"url\(([^)]+)\)", self.style)
        self.assertGreater(len(files), 10)
        for file in files:
            with self.subTest(file=file):
                self.assertTrue((WEBSITE / file).is_file())

    def test_the_page_loads_nothing_from_other_servers(self):
        self.assertEqual([address for address in self.page.loaded if ":" in address], [])
        self.assertNotRegex(self.style, r"url\(.?(https?:|//)|@import")

    def test_each_link_in_the_page_has_its_section(self):
        for link in self.page.links:
            if link.startswith("#"):
                self.assertIn(link[1:], self.page.anchors)

    def test_no_name_of_a_value_is_left(self):
        self.assertNotRegex((WEBSITE / "index.html").read_text(encoding="utf-8"), r"\{[a-z]+\}")

    def test_goussier_has_each_letter_of_the_page(self):
        self.assertEqual(set(self.page.goussier), set(STYLES))
        for style, text in self.page.goussier.items():
            with self.subTest(style=style):
                self.assertEqual(text - characters(FONTS / f"Goussier-{style}.otf"), set())

    def test_the_comparison_has_each_letter_in_libertinus(self):
        self.assertEqual(set(self.page.libertinus), {"Regular", "Italic", "SemiboldItalic", "Bold", "BoldItalic"})
        for style, text in self.page.libertinus.items():
            with self.subTest(style=style):
                self.assertEqual(text - characters(WEBSITE / "fonts" / f"Libertinus-{style}.woff2"), set())

    def test_the_two_parts_of_a_web_font_make_the_full_font(self):
        for style in STYLES:
            with self.subTest(style=style):
                latin, more = (characters(WEBSITE / "fonts" / f"{style}-{part}.woff2") for part in ("latin", "more"))
                self.assertEqual(latin | more, characters(FONTS / f"Goussier-{style}.otf"))
                self.assertEqual(latin & more, set())

    def test_the_web_fonts_keep_the_kerning(self):
        for style in STYLES:
            with self.subTest(style=style):
                full = (FONTS / f"Goussier-{style}.otf").read_bytes()
                self.assertEqual(width(web_font(f"{style}-latin"), "VANITY FAIR"), width(full, "VANITY FAIR"))
                self.assertEqual(width(web_font(f"{style}-more"), "ΤΑΥΤΑ"), width(full, "ΤΑΥΤΑ"))

    def test_the_download_has_all_fonts_and_the_license(self):
        (path,) = WEBSITE.glob("*.zip")
        self.assertIn(path.name, self.page.links)
        with zipfile.ZipFile(path) as archive:
            names = {name.removeprefix(f"{path.stem}/") for name in archive.namelist()}
            self.assertEqual(
                names,
                {"OFL.txt"}
                | {f"Goussier-{style}.otf" for style in STYLES}
                | {f"web/Goussier-{style}.woff2" for style in STYLES},
            )
            for style in STYLES:
                font = (FONTS / f"Goussier-{style}.otf").read_bytes()
                self.assertEqual(archive.read(f"{path.stem}/Goussier-{style}.otf"), font)


if __name__ == "__main__":
    unittest.main()
