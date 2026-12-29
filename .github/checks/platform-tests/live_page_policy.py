# Live tests of the desktop app with a script of the tests in its page. They build the host again in the folder in which
# Cargo built the published one, with a page that also loads that script. The script puts code as text into the page and
# opens each part of the page that loads something. It writes to the output of the app which code ran and what the
# Content Security Policy of tauri.conf.json blocked. The policy must block all of that code, a picture in an address
# and nothing else. The script also draws the icons that the app saved from the made-up game files, and tries what the
# capabilities of the page have to refuse in the data folder. It loses one answer of the page to the host, which must
# ask again, and tells which names of the characters .NET handed the page. The tests need the publish of the desktop
# app before them, and on Linux the session that linux_session.sh starts. They send no input, because Windows gives the
# foreground to no app that a second run of Python starts.
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

from browsers.drawn_icons import DRAWN_NAMES, SCRIPTS, SHOWN_ICONS, bundle_script
from browsers.loaded_game_data import ready
from desktop.kept_files import keep_game_files
from desktop.live_run import run_live_tests
from desktop.told_game import EXPECTED_FACTS, EXPECTED_NAMES, RECORD_GAMES, TOLD_FACTS, TOLD_GAMES, TOLD_NAMES
from driver.app_data import app_data_folder, error_log_path, images_folder
from driver.clock import Clock
from driver.launched_process import LaunchedProcess
from driver.synchronizer import wait_until
from driver.systems import WINDOWS
from text_files import ENCODING

HOST = Path("PalworldRandomizer.Desktop").resolve()
CARGO = Path(Path(__file__).parents[1].joinpath("CargoFolder.txt").read_text(encoding=ENCODING)).resolve()
BUILT = CARGO.parent
EXECUTABLE = CARGO / "release" / f"PalworldRandomizer{'.exe' if sys.platform == WINDOWS else ''}"
RUN_SECONDS = 90

# The seconds after which the build and the run count as stuck.
LIMIT_SECONDS = 1200

# The folder of the page with the script. Tauri takes a path that starts with the letter of a drive for an address, so
# the settings name it from the folder of the host.
PLANTED_PAGE = BUILT / "planted-page"

# The page of the app, the start of its head and the script of the test, which the head loads first.
PAGE = "index.html"
HEAD = "<head>\n"
SCRIPT = "Planted.js"

# The script that draws the icons, which the script of the test loads.
ICON_SCRIPT = "DesktopIcons"

# What the lines of the script in the output start with, and the lines of code that ran, of a blocked address or code
# with its directive, of the refused call of eval, of what shows for the icons, of a file that the host refused or did
# not refuse, of the names of the characters, of what else the lists of the game tell, of the end, once the page shows
# the licenses, and of the first answer of the page after the lost one.
PLANTED = "Planted "
RAN = "ran "
BLOCKED = "blocked "
REFUSED = "refused eval"
DREW = "drew "
FORBIDDEN = "forbidden "
PERMITTED = "permitted "
NAMED = "named "
TOLD = "told "
DONE = "done"
ANSWERED = "answered again"

# The directive and the address or the kind of the picture and of each piece of code that the policy blocks, in
# alphabetical order.
BLOCKED_CONTENTS = ["img-src data", "script-src eval", "script-src-attr inline", "script-src-elem data",
    "script-src-elem inline"]

# The setting of Cargo that builds the crate of the host without optimization. The policy does not depend on it, and the
# link step, which optimizes all crates together, then takes a quarter of its time.
UNOPTIMIZED = 'profile.release.package."palworld-randomizer".opt-level=0'

# The icons as the app names them on this system.
DRAWN_PATHS = [str(Path(name)) for name in DRAWN_NAMES]

# The paths in the data folder of the folder of the icons, of one icon and of the error log.
ICON_FOLDER = images_folder().name
SAVED_ICON = f"{ICON_FOLDER}/{DRAWN_NAMES[0]}"
ERROR_LOG_FILE = error_log_path().relative_to(app_data_folder()).as_posix()

# What the page may not do in the data folder: a command of Tauri with the path that it gets. The page may use each
# command, but not at that path.
FORBIDDEN_WORK = (("read_file", ERROR_LOG_FILE), ("read_file", f"{ICON_FOLDER}/draft.txt"),
    ("read_text_file", SAVED_ICON), ("open", SAVED_ICON), ("read_dir", ICON_FOLDER), ("exists", SAVED_ICON),
    ("stat", SAVED_ICON), ("mkdir", f"{ICON_FOLDER}/New"), ("remove", SAVED_ICON))

# The text by which the script tells a path that the host refuses from every other error.
PATH_REFUSAL = "forbidden path"

# The function of the script that waits until the game data is loaded, draws the icons and tries FORBIDDEN_WORK. Its
# number is that of the app's data folder among the base folders of Tauri.
ICON_CODE = f"""
const dataFolder = 15;
const tryIcons = async () => {{
    await find(".files-status", status => status.textContent.includes({json.dumps(ready())}));
    const {{ DrawDesktopIcons: draw }} = await import("./{SCRIPTS}/{ICON_SCRIPT}.js");
    const icons = draw({json.dumps(DRAWN_PATHS)});

    while (icons.Shown().includes("")) {{
        await pause();
    }}
    log(`{DREW}${{JSON.stringify(icons.Shown())}}`);

    for (const [command, path] of {json.dumps(FORBIDDEN_WORK)}) {{
        try {{
            await __TAURI_INTERNALS__.invoke(`plugin:fs|${{command}}`, {{ path, options: {{ baseDir: dataFolder }} }});
            log(`{PERMITTED}${{command}} ${{path}}`);
        }} catch (error) {{
            const start = String(error).includes({json.dumps(PATH_REFUSAL)}) ? "{FORBIDDEN}" : "{PERMITTED}";
            log(`${{start}}${{command}} ${{path}}`);
        }}
    }}
}};
"""

# The part of the script that writes the names of the characters and the facts of the lists once the game is loaded. The
# output of the app does not keep every letter on Windows, so the lines hold the code of each one outside ASCII.
NAMES_CODE = f"""
const logValue = (start, value) => log(start + JSON.stringify(value).replace(/[^ -~]/g,
    letter => `\\\\u${{letter.charCodeAt(0).toString(16).padStart(4, "0")}}`));
const tellNames = async () => {{
    while ({TOLD_GAMES}.length === 0) {{
        await pause();
    }}
    logValue("{NAMED}", {TOLD_NAMES});
    logValue("{TOLD}", {TOLD_FACTS});
}};
"""

# The script. It adds code to the page as an element, as an address, as a handler in markup and through eval. Of the
# answers of the page, which go to the host through fetch, it sends the first one, that the UI shows, and loses the
# second. Its first numbers are the level of a line of information in the log of Tauri, and the milliseconds between two
# looks for an element and those in which the policy can still report code that it blocked.
PLANTED_CODE = """
const informationLevel = 3;
const lookPause = 100;
const lateReports = 2000;
const pause = () => new Promise(resolve => setTimeout(resolve, lookPause));
const log = text => __TAURI_INTERNALS__.invoke("plugin:log|log",
    { level: informationLevel, message: `Planted ${text}` });
const send = globalThis.fetch;
let answers = 0;
globalThis.fetch = (address, options) => {
    if (/"event":"PageAnswered"/.test(options?.body)) {
        answers++;
        if (answers === 2) {
            return new Promise(() => {});
        }
        if (answers === 3) {
            log("answered again");
        }
    }
    return send(address, options);
};
globalThis.ran = way => log(`ran ${way}`);
addEventListener("securitypolicyviolation", event => log(`blocked ${event.effectiveDirective} ${event.blockedURI}`));
const find = async (selector, accept = () => true) => {
    while (true) {
        const element = document.querySelector(selector);
        if (element !== null && accept(element)) {
            return element;
        }
        await pause();
    }
};
addEventListener("load", async () => {
    const element = document.createElement("script");
    element.textContent = "ran('element')";
    const address = document.createElement("script");
    address.src = "data:text/javascript,ran('address')";
    const markup = document.createElement("div");
    markup.innerHTML = "<img src=\\"none\\" onerror=\\"ran('handler')\\">";
    const picture = document.createElement("img");
    picture.src = "data:image/gif;base64,R0lGODlhAQABAAAAACw=";
    document.body.append(element, address, markup, picture);
    try {
        eval("ran('eval')");
    } catch {
        log("refused eval");
    }
    (await find("button[aria-label=Settings]")).click();
    await tryIcons();
    (await find("li:last-child > .category")).click();
    (await find("details.licenses summary")).click();
    await find(".licenses-text", box => box.value.includes("\\ntauri 2."));
    await tellNames();
    setTimeout(() => log("done"), lateReports);
});
"""


# Builds the host with the script of the test in a copy of its page.
def build_planted_host() -> None:
    shutil.rmtree(PLANTED_PAGE, ignore_errors=True)
    shutil.copytree(BUILT / "page", PLANTED_PAGE)
    (PLANTED_PAGE / SCRIPT).write_text(RECORD_GAMES + PLANTED_CODE + ICON_CODE + NAMES_CODE, encoding=ENCODING)
    bundle_script(ICON_SCRIPT, PLANTED_PAGE)
    text = (PLANTED_PAGE / PAGE).read_text(encoding=ENCODING)

    if text.count(HEAD) != 1:
        raise ValueError(f"{PAGE} does not hold {HEAD!r} once.")

    planted = text.replace(HEAD, f'{HEAD}<script src="{SCRIPT}"></script>\n')
    (PLANTED_PAGE / PAGE).write_text(planted, encoding=ENCODING)
    settings = json.loads((BUILT / "HostSettings.json").read_text(encoding=ENCODING))
    settings["build"] = {"frontendDist": Path(os.path.relpath(PLANTED_PAGE, HOST)).as_posix()}
    subprocess.run(["cargo", "build", "--release", "--locked", "--config", UNOPTIMIZED, "--target-dir",
        str(CARGO)], cwd=HOST, env={**os.environ, "TAURI_CONFIG": json.dumps(settings)}, check=True)


# Runs the app, with two game files that the user chose before and without a saved icon, until its script is done and
# the page has answered again, for at most RUN_SECONDS, prints its output and returns the lines of the script without
# what they start with.
def run_planted_host() -> list[str]:
    keep_game_files()
    shutil.rmtree(images_folder(), ignore_errors=True)
    app = LaunchedProcess(EXECUTABLE)
    app.start()

    # The lines that the script wrote so far.
    def written() -> list[str]:
        return [line.removeprefix(PLANTED) for line in app.output().splitlines() if line.startswith(PLANTED)]

    try:
        return wait_until(Clock(), "run the script of the test", f"the lines {DONE!r} and {ANSWERED!r}", written,
            lambda lines: {DONE, ANSWERED}.issubset(lines), RUN_SECONDS, app.require_running)
    finally:
        app.stop()
        print(app.output(), flush=True)


# The desktop app whose page also runs the script of the tests.
class PlantedPageTests(unittest.TestCase):
    # Builds and runs the app once for all tests.
    @classmethod
    def setUpClass(cls) -> None:
        build_planted_host()
        cls.lines = run_planted_host()

    # The rest of each line of the script that starts with the text.
    def _rests_after(self, start: str) -> list[str]:
        return [line.removeprefix(start) for line in self.lines if line.startswith(start)]

    # The policy blocks every script that comes into the page as text, each once, and nothing that the page itself
    # loads: its styles, fonts, pictures and icons, the connection to the host and the file with the licenses.
    def test_only_the_scripts_of_the_app_run(self) -> None:
        blocked = sorted(self._rests_after(BLOCKED))
        self.assertEqual([], [line for line in self.lines if line.startswith(RAN)])
        self.assertIn(REFUSED, self.lines)
        self.assertEqual(BLOCKED_CONTENTS, blocked)

    # The page shows the picture of each icon that the app saved just now, by the name that .NET gave it on this system,
    # and the text in the place of a missing one.
    def test_the_page_shows_the_saved_icons(self) -> None:
        drawn, = self._rests_after(DREW)
        self.assertEqual(SHOWN_ICONS, json.loads(drawn))

    # The page may read the icons, and may neither do anything else in their folder nor read the error log.
    def test_the_page_gets_nothing_else_from_the_data_folder(self) -> None:
        tried = [line for line in self.lines if line.startswith((FORBIDDEN, PERMITTED))]
        self.assertCountEqual([f"{FORBIDDEN}{command} {path}" for command, path in FORBIDDEN_WORK], tried)

    # .NET hands the page the names of the characters in the languages of the app.
    def test_the_page_gets_the_names_of_the_characters(self) -> None:
        named, = self._rests_after(NAMED)
        self.assertEqual(EXPECTED_NAMES, json.loads(named))

    # .NET hands the page the words of the game, the element types, the levels and the symbols.
    def test_the_page_gets_the_facts_of_the_lists(self) -> None:
        told, = self._rests_after(TOLD)
        self.assertEqual(EXPECTED_FACTS, json.loads(told))

    # The host asks a page again whose answer got lost, long before it would tell the user that the app does not
    # respond.
    def test_a_lost_answer_is_asked_for_again(self) -> None:
        self.assertIn(ANSWERED, self.lines)


if __name__ == "__main__":
    run_live_tests(LIMIT_SECONDS)
