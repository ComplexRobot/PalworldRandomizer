# The pictures of the icons that the app saved from the made-up files, as PageReports/DrawIcons.tsx draws them for the
# checks in a page of a real browser or of the desktop app.
import json
import subprocess
from pathlib import Path

from browsers.loaded_game_data import CUT_ICONS, ICON_NAMES
from browsers.script_constants import constant
from file_kinds import RENDERER
from text_files import ENCODING
from unreal_files import TILE_SIDE

# The folder of the scripts that draw the icons, below that of the renderer.
SCRIPTS = "PageReports"

# The names of the icons to draw, of which the app saves all but the last one.
DRAWN_NAMES = (*ICON_NAMES, "PalIcon/T_none.png")

# What shows for an icon: the size of the picture of each made-up texture, or of its visible part, or the text in the
# place of a missing one.
PICTURE = f"{2 * TILE_SIDE}x{2 * TILE_SIDE}"
VISIBLE_PART = f"{TILE_SIDE}x{TILE_SIDE}"
NO_PICTURE = json.loads(constant("_noPicture", Path(RENDERER, SCRIPTS, "DrawIcons.tsx").read_text(encoding=ENCODING)))

# What shows for DRAWN_NAMES while the page can draw every saved icon.
SHOWN_ICONS = [*(VISIBLE_PART if name in CUT_ICONS else PICTURE for name in ICON_NAMES), NO_PICTURE]


# Bundles the script of the name in SCRIPTS, with everything that it imports, into the folder and returns the path of
# the bundle there. The build of the app has to have installed the npm packages before.
def bundle_script(name: str, folder: Path) -> Path:
    subprocess.run(["node", "--import", "jiti/register", "Bundling/Bundle.ts", "--outdir", str(folder.resolve()),
        f"{SCRIPTS}/{name}.tsx"], cwd=RENDERER, check=True)
    return folder / SCRIPTS / f"{name}.js"
