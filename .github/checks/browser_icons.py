# The check of the pictures of the icons in a real browser, for browser_game_data.py: the page draws the icons that a
# loading of the made-up files left in its database, with the code of the app.
import base64
import json
from pathlib import Path

from browsers.drawn_icons import DRAWN_NAMES, NO_PICTURE, SHOWN_ICONS, bundle_script

# The folder of the bundled script, and the script with what it draws in the page.
BUNDLES = Path(".build", "icon-scripts")
SCRIPT = "globalThis.browserCheckIconScript"
ICONS = "globalThis.browserCheckIcons"

# What shows for each icon now.
SHOWN = f"{ICONS}.Shown()"


# Draws the icons and checks that each saved one shows its picture, and the missing one the text in its place.
def check_pictures(page, results):
    script = base64.b64encode(bundle_script("BrowserIcons", BUNDLES).read_bytes()).decode()
    page.value(f"{SCRIPT} = {json.dumps(f'data:text/javascript;base64,{script}')}, null")
    page.value(f"import({SCRIPT}).then(module => {{ {ICONS} = module.DrawBrowserIcons({json.dumps(DRAWN_NAMES)}); }})")
    results.check_value(page, "Pictures of the saved icons", SHOWN, SHOWN_ICONS)


# Checks that the page keeps its pictures after another program put files that are no pictures in the place of the
# icons, until it reads them anew as after a loading, and that each damaged icon then shows the text in its place.
def check_damaged_icons(page, results):
    results.check_value(page, "Pictures before another read of the icons", SHOWN, SHOWN_ICONS)
    page.value(f"{ICONS}.Renew()")
    results.check_value(page, "Damaged icons after another read", SHOWN, [NO_PICTURE] * len(DRAWN_NAMES))
