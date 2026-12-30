# Goussier

[Website and download](https://getpresswork.github.io/goussier/)

Goussier is a serif font family for books. It is a changed version of Libertinus Serif 7.051, and it corrects faults that show on a printed page. Some of its letters follow an engraving of 1769. It has six styles: regular, semibold, and bold, each with an italic.

Goussier is not complete yet. Its version number is below 1.0 until [Presswork](https://github.com/getpresswork/presswork) includes it.

![The same four passages in Libertinus Serif and in Goussier, with marks at the faults of Libertinus Serif](before-after.png)

Louis-Jacques Goussier drew more than 900 plates for the *Encyclopédie* of Denis Diderot. Some of them show how to set and print a page. On the first of these, he drew three lines of type. The R, the K, and the flat tops of the stems in this font come from there.

![The type on the plate, and the same words in Libertinus Serif and in Goussier](letters.png)

## Use the font

Install the six files in [`fonts`](fonts). The [website](https://getpresswork.github.io/goussier/) has them as one download, together with the fonts for websites. In Typst, select the family by its name:

```typ
#set text(font: "Goussier")
```

A document that asks for Libertinus Serif continues to use Libertinus Serif.

## The changes

This repository contains no changed copy of the Libertinus sources. Each change is a patch with its own tests, and the build applies the patches in sequence.

| Patch | Effect |
| --- | --- |
| 1 | The kerning of the semibold italic is correct. In Libertinus Serif, its values apply to the wrong letters. |
| 2 | The closing square bracket of the semibold styles has the correct distance to the letter before it. |
| 3 | Pairs that touched each other have more room, for example "(f" and "gj" in the italic styles. |
| 4 | The Vietnamese letters with a horn are complete in the bold italic. |
| 5 | The Greek capitals with accents have the correct width in the semibold italic. |
| 6 | The Greek letters with accents have the correct weight and width in the bold italic. |
| 7 | The accents of 15 capital letters have the correct height in the bold styles. |
| 8 | The family has its own name. |
| 9 | R and K have a curved leg that ends in a small toe, as on the plate of Goussier. |
| 10 | The upright letters with a stem, such as l, h, and n, have flat tops, as on the same plate. The italics stay as they are. |

The letters of the regular style have the same widths as in Libertinus Serif. A test book of 521 pages has the same line breaks in both fonts.

## Build the fonts

You need Git and Python 3.12 or later.

```sh
python3 -m venv build/tools
build/tools/bin/pip install --requirement requirements.txt
build/tools/bin/python build.py
FONTS=fonts build/tools/bin/python -m unittest discover -s build/source/tests
```

The same patches always give the same files. GitHub builds the fonts for each push, and compares them with the files in `fonts`.

## Build the website

The website is in the folder `website`, and GitHub builds it for each push. To see it on your computer:

```sh
build/tools/bin/python website/build.py build/website
WEBSITE=build/website build/tools/bin/python -m unittest discover -s website
build/tools/bin/python -m http.server --directory build/website
```

The folder `website/libertinus` has the letters of Libertinus Serif 7.051 for the comparison. After a change of the text in the comparison, download [Libertinus 7.051](https://github.com/alerque/libertinus/releases/tag/v7.051), and run `website/build.py --libertinus FOLDER` with the folder of its OTF files.

## Change a patch

1. Clone the sources, and apply the patches. Each patch becomes one commit:

   ```sh
   git clone --branch v7.051 https://github.com/alerque/libertinus.git ../goussier-source
   git -C ../goussier-source switch --create goussier
   git -C ../goussier-source am "$PWD"/patches/*.patch
   ```

2. Change the sources in the clone, and commit the change with its tests.
3. Write the commits into this repository:

   ```sh
   rm patches/*.patch
   git -C ../goussier-source format-patch --zero-commit --no-numbered --output-directory "$PWD/patches" v7.051
   ```

4. Build the fonts, run the tests, and commit the patches together with the new fonts.

## License

The font, its patches, and its build script have the [SIL Open Font License 1.1](OFL.txt). [Libertinus](https://github.com/alerque/libertinus) is the work of the Libertinus Project Authors, and comes from Linux Libertine by Philipp H. Poll.
