# Makes the five fonts of the browser build and their two licence texts. For each language of FONTS it downloads
# the Noto Sans font from Google's fonts repo at COMMIT, sets it to regular weight, cuts it to the characters of the
# language's name in PalworldRandomizer.Core/Metadata/Languages.yml and writes it beside this script, keeping the
# source font's time stamp so that a run on unchanged names writes the same bytes. It writes the licence
# text from the same folder of the fonts repo into the browser host's wwwroot, and fails when two fonts that share a
# licence file come with different texts. The cut fonts keep every English name record, the copyright and licence
# fields among them. Prints each font's characters, size and family name. Needs the network and the Python packages
# fonttools and pyyaml, and runs by hand only: python3 -B PalworldRandomizer.Browser/Fonts/make_fonts.py
import io
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import yaml
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

COMMIT = "97b86ff6f36da243cc5de16185f9e82eebec2970"
SOURCE = f"https://raw.githubusercontent.com/google/fonts/{COMMIT}/ofl/"
REGULAR_WEIGHT = 400
FAMILY_NAME_ID = 1
COPYRIGHT_NAME_ID = 0
LICENCE_NAME_ID = 13
RESERVED_NAME = "Source"
FONTS_FOLDER = Path(__file__).resolve().parent
WEB_ROOT = FONTS_FOLDER.parent / "wwwroot"
LANGUAGES = FONTS_FOLDER.parents[1] / "PalworldRandomizer.Core" / "Metadata" / "Languages.yml"

# Language code, folder and file in the fonts repo, the cut font's file name and its licence text's file name.
FONTS = [
    ("zh-Hans", "notosanssc", "NotoSansSC[wght].ttf", "NotoSansSC.ttf", "NotoSansCJK-LICENSE.txt"),
    ("zh-Hant", "notosanstc", "NotoSansTC[wght].ttf", "NotoSansTC.ttf", "NotoSansCJK-LICENSE.txt"),
    ("ja", "notosansjp", "NotoSansJP[wght].ttf", "NotoSansJP.ttf", "NotoSansCJK-LICENSE.txt"),
    ("ko", "notosanskr", "NotoSansKR[wght].ttf", "NotoSansKR.ttf", "NotoSansCJK-LICENSE.txt"),
    ("th", "notosansthai", "NotoSansThai[wdth,wght].ttf", "NotoSansThai.ttf", "NotoSansThai-LICENSE.txt"),
]


def download(path):
    with urllib.request.urlopen(SOURCE + urllib.parse.quote(path)) as response:
        return response.read()


def regular(font_bytes):
    font = TTFont(io.BytesIO(font_bytes), recalcTimestamp=False)
    limits = {axis.axisTag: REGULAR_WEIGHT if axis.axisTag == "wght" else None for axis in font["fvar"].axes}
    return instancer.instantiateVariableFont(font, limits, updateFontNames=True)


def cut(font, characters):
    options = subset.Options()
    options.name_IDs = ["*"]
    subsetter = subset.Subsetter(options)
    subsetter.populate(text=characters)
    subsetter.subset(font)


def write_licence(folder, file_name, written):
    text = download(f"{folder}/OFL.txt")
    if written.setdefault(file_name, text) != text:
        sys.exit(f"{folder}/OFL.txt differs from the text already written to {file_name}")
    (WEB_ROOT / file_name).write_bytes(text)


names = {language["code"]: language["name"] for language in yaml.safe_load(LANGUAGES.read_text(encoding="utf-8"))}
print(f"Google fonts repo at {COMMIT}")
written = {}
for code, folder, source_file, font_file, licence_file in FONTS:
    characters = "".join(sorted(set(names[code])))
    font = regular(download(f"{folder}/{source_file}"))
    cut(font, characters)
    family = font["name"].getDebugName(FAMILY_NAME_ID)
    if RESERVED_NAME in family:
        sys.exit(f"{font_file}: the family name {family} holds the reserved name {RESERVED_NAME}")
    font.save(FONTS_FOLDER / font_file)
    write_licence(folder, licence_file, written)
    has_copyright = font["name"].getDebugName(COPYRIGHT_NAME_ID) is not None
    has_licence = font["name"].getDebugName(LICENCE_NAME_ID) is not None
    print(f"{font_file}: {code} {names[code]} {len(characters)} characters {characters}, "
        f"{(FONTS_FOLDER / font_file).stat().st_size} bytes, family {family}, "
        f"copyright field {has_copyright}, licence field {has_licence}")
for licence_file in written:
    print(f"{licence_file}: {(WEB_ROOT / licence_file).stat().st_size} bytes")
