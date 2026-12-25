# Makes the fonts that both apps ship beside Inter, and their license texts, in the folder of this script. Each font is
# cut to the characters that the app draws with it:
# - For each language of LANGUAGE_FONTS it downloads the Noto Sans font from Google's fonts repo at NOTO_COMMIT, sets it
#   to regular weight and cuts it to the characters of the language's name in
#   PalworldRandomizer.Core/Metadata/Languages.yml. These fonts go into the folder Noto.
# - It downloads Fluent System Icons from Microsoft's repo of the icons at SYMBOL_COMMIT and cuts it to the characters
#   that UI/Shared/SymbolText.tsx names. It makes all outer outlines of a symbol turn the same way and its holes the
#   other way, and leaves the symbol at its place. macOS draws an outline that turns against the others with thinner
#   strokes.
# A cut font keeps the time stamp of its source, so that a run on unchanged characters with the same versions of the
# packages writes the same bytes, and every English name record, the copyright and license fields among them. The
# license text of each font comes from the repo of the font, without the spaces at the ends of its lines. Fails when two
# fonts that share a license file come with different texts, when a font lacks a character and when the family name of a
# Noto font holds RESERVED_NAME. Prints each font's characters, size and family name. Needs the network and runs by hand
# only:
# pip install --constraint .github/checks/PythonPackages.txt fonttools PyYAML skia-pathops
# python3 -B PalworldRandomizer.DomRenderer/Fonts/make_fonts.py
import io
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import yaml
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.ttLib.removeOverlaps import removeOverlaps
from fontTools.varLib import instancer

NOTO_COMMIT = "97b86ff6f36da243cc5de16185f9e82eebec2970"
NOTO_SOURCE = f"https://raw.githubusercontent.com/google/fonts/{NOTO_COMMIT}/ofl/"
REGULAR_WEIGHT = 400
FAMILY_NAME_ID = 1
COPYRIGHT_NAME_ID = 0
LICENSE_NAME_ID = 13
RESERVED_NAME = "Source"
FONTS_FOLDER = Path(__file__).resolve().parent
NOTO_FOLDER = FONTS_FOLDER / "Noto"
RENDERER_FOLDER = FONTS_FOLDER.parent
LANGUAGES = RENDERER_FOLDER.parent / "PalworldRandomizer.Core" / "Metadata" / "Languages.yml"

# Language code, folder and file in the fonts repo, the cut font's file name and its license text's file name.
LANGUAGE_FONTS = [
    ("zh-Hans", "notosanssc", "NotoSansSC[wght].ttf", "NotoSansSC.ttf", "NotoSansCJK-LICENSE.txt"),
    ("zh-Hant", "notosanstc", "NotoSansTC[wght].ttf", "NotoSansTC.ttf", "NotoSansCJK-LICENSE.txt"),
    ("ja", "notosansjp", "NotoSansJP[wght].ttf", "NotoSansJP.ttf", "NotoSansCJK-LICENSE.txt"),
    ("ko", "notosanskr", "NotoSansKR[wght].ttf", "NotoSansKR.ttf", "NotoSansCJK-LICENSE.txt"),
    ("th", "notosansthai", "NotoSansThai[wdth,wght].ttf", "NotoSansThai.ttf", "NotoSansThai-LICENSE.txt"),
]

# Release 1.1.348 of Fluent System Icons, its font, and the cut font's file name and its license text's file name.
SYMBOL_COMMIT = "b9d852d0c2b4d4a8e3c23873b83afae8964d74e1"
SYMBOL_SOURCE = f"https://raw.githubusercontent.com/microsoft/fluentui-system-icons/{SYMBOL_COMMIT}/"
SYMBOL_SOURCE_FONT = "fonts/FluentSystemIcons-Regular.ttf"
SYMBOL_FONT = FONTS_FOLDER / "FluentSystemIcons-Regular.ttf"
SYMBOL_LICENSE = FONTS_FOLDER / "FluentSystemIcons-Regular-LICENSE.txt"

# The module that names the characters of the symbols, and the escape of such a character in it.
SYMBOLS = RENDERER_FOLDER / "UI" / "Shared" / "SymbolText.tsx"
SYMBOL_ESCAPE = re.compile(r"\\u([0-9A-F]{4})")

# The spaces before a line break in a license text.
SPACES_AT_LINE_END = re.compile(rb" +$", re.MULTILINE)


# The bytes of the file at the address.
def download(address):
    with urllib.request.urlopen(address) as response:
        return response.read()


# The font in the bytes, which keeps its time stamp when it is saved.
def read_font(font_bytes):
    return TTFont(io.BytesIO(font_bytes), recalcTimestamp=False)


# The variable font at regular weight.
def regular(font):
    limits = {axis.axisTag: REGULAR_WEIGHT if axis.axisTag == "wght" else None for axis in font["fvar"].axes}
    return instancer.instantiateVariableFont(font, limits, updateFontNames=True)


# Cuts the font to the characters. Fails when it lacks one of them.
def cut(font, characters):
    options = subset.Options()
    options.name_IDs = ["*"]
    options.ignore_missing_unicodes = False
    subsetter = subset.Subsetter(options)
    subsetter.populate(text=characters)
    subsetter.subset(font)


# Downloads the license text from the address and writes it to the path. Written holds the text of each license file so
# far.
def write_license(address, path, written):
    text = SPACES_AT_LINE_END.sub(b"", download(address))

    if written.setdefault(path, text) != text:
        sys.exit(f"A font comes with another license text than the one already written to {path.name}")

    path.write_bytes(text)


# Cuts the font to the characters, writes it to the path and prints what it holds.
def write_font(font, characters, path):
    cut(font, characters)
    font.save(path)
    names = font["name"]
    listed = " ".join(f"U+{ord(character):04X}" for character in characters)
    has_copyright = names.getDebugName(COPYRIGHT_NAME_ID) is not None
    has_license = names.getDebugName(LICENSE_NAME_ID) is not None
    print(f"{path.name}: {len(characters)} characters {listed}, {path.stat().st_size} bytes, "
        f"family {names.getDebugName(FAMILY_NAME_ID)}, copyright field {has_copyright}, license field {has_license}")


# Makes the font of each language name and its license text.
def make_language_fonts(written):
    names = {language["code"]: language["name"] for language in yaml.safe_load(LANGUAGES.read_text(encoding="utf-8"))}
    print(f"Google fonts repo at {NOTO_COMMIT}")

    for code, folder, source_file, font_file, license_file in LANGUAGE_FONTS:
        font = regular(read_font(download(NOTO_SOURCE + urllib.parse.quote(f"{folder}/{source_file}"))))
        family = font["name"].getDebugName(FAMILY_NAME_ID)

        if RESERVED_NAME in family:
            sys.exit(f"{font_file}: the family name {family} holds the reserved name {RESERVED_NAME}")

        write_font(font, "".join(sorted(set(names[code]))), NOTO_FOLDER / font_file)
        write_license(f"{NOTO_SOURCE}{folder}/OFL.txt", NOTO_FOLDER / license_file, written)


# Makes the font of the symbols and its license text.
def make_symbol_font(written):
    escapes = SYMBOL_ESCAPE.findall(SYMBOLS.read_text(encoding="utf-8"))
    print(f"Fluent System Icons repo at {SYMBOL_COMMIT}")
    font = read_font(download(SYMBOL_SOURCE + SYMBOL_SOURCE_FONT))
    characters = sorted({chr(int(escape, 16)) for escape in escapes})
    glyphs = font.getBestCmap()
    places = dict(font["hmtx"].metrics)
    removeOverlaps(font, [glyphs[ord(character)] for character in characters])
    font["hmtx"].metrics = places
    write_font(font, "".join(characters), SYMBOL_FONT)
    write_license(f"{SYMBOL_SOURCE}LICENSE", SYMBOL_LICENSE, written)


# Makes every font and prints the size of each license text.
def main():
    written = {}
    make_language_fonts(written)
    make_symbol_font(written)

    for path in written:
        print(f"{path.name}: {path.stat().st_size} bytes")


main()
