# What tells that the app loaded the game data of the made-up files: the text of Setup, and the icons in the database of
# the page, whose names the script of the app holds.
import json
from pathlib import Path

from browsers.planted_files import GAME_VERSION
from browsers.script_constants import constant
from desktop.setup_texts import READY
from made_up_game_files import ASSETS, KNOWN_ELEMENTS, WORK_KINDS, element_picture, object_name, work_picture

ICONS_SCRIPT = Path("PalworldRandomizer.DomRenderer/Browser/IconStore.ts").read_text(encoding="utf-8")

# The name of the database of the icons, and of its part that holds them.
ICON_DATABASE = json.loads(constant("_databaseName", ICONS_SCRIPT))
ICON_PART = json.loads(constant("_storeName", ICONS_SCRIPT))


# The name under which .NET saves the picture at the path as a symbol.
def symbol_name(path: str) -> str:
    return f"Symbol/{object_name(path)}.png"


# The names of the symbol for an alpha, of the pictures of the kinds of work suitability and of the symbol for the
# night. .NET cuts the empty edge off each of them.
CUT_ICONS = (symbol_name(ASSETS["AlphaSymbol"]), *sorted(symbol_name(work_picture(name)) for name in WORK_KINDS),
    symbol_name(ASSETS["NightSymbol"]))

# The names of the icons that the made-up archive holds, as .NET saves them, in the order of the database.
ICON_NAMES = ["InventoryItemIcon/T_itemicon_Weapon_Bat.png", "PalIcon/Human/T_CommonHuman_icon_normal.png",
    "PalIcon/T_MadeUpPal.png", "PalIcon/T_icon_unknown.png",
    *(symbol_name(element_picture(name)) for name in KNOWN_ELEMENTS), *CUT_ICONS]


# What Setup says once the data of the version is loaded.
def ready(version: str = GAME_VERSION) -> str:
    return READY.format(version)
