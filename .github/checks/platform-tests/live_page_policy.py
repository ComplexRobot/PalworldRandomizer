# A live test of the Content Security Policy that tauri.conf.json gives the page of the desktop app. Builds the host
# again in the folder in which Cargo built the published one, with a page that also loads a script of the test. That
# script puts code as text into the page and opens each part of the page that loads something. It writes to the output
# of the app which code ran and what the policy blocked. The policy must block all of that code and nothing else. The
# test needs the publish of the desktop app before it, and on Linux the session that linux_session.sh starts. It sends
# no input, because Windows gives the foreground to no app that a second run of Python starts.
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from driver.systems import WINDOWS

HOST = Path("PalworldRandomizer.Tauri").resolve()
BUILT = Path(".build/Release/PalworldRandomizer.AppProcess/obj").resolve()
EXECUTABLE = BUILT / "cargo" / "release" / f"PalworldRandomizer{'.exe' if sys.platform == WINDOWS else ''}"
RUN_SECONDS = 90
POLL_SECONDS = 0.1

# The folder of the page with the script. Tauri takes a path that starts with the letter of a drive for an address, so
# the settings name it from the folder of the host.
PLANTED_PAGE = BUILT / "planted-page"

# The page of the app, the start of its head and the script of the test, which the head loads first.
PAGE = "index.html"
HEAD = "<head>\n"
SCRIPT = "Planted.js"

# What the lines of the script in the output start with, and the lines of code that ran, of a blocked address or code
# with its directive, of the refused call of eval and of the end, once the page shows the licenses.
PLANTED = "Planted "
RAN = "ran "
BLOCKED = "blocked "
REFUSED = "refused eval"
DONE = "done"

# The directive and the address or the kind of each piece of code that the policy blocks, in alphabetical order.
BLOCKED_CODE = ["script-src eval", "script-src-attr inline", "script-src-elem data", "script-src-elem inline"]

# The setting of Cargo that builds the crate of the host without optimization. The policy does not depend on it, and the
# link step, which optimizes all crates together, then takes a quarter of its time.
UNOPTIMIZED = 'profile.release.package."palworld-randomizer".opt-level=0'

# The script. It adds code to the page as an element, as an address, as a handler in markup and through eval.
PLANTED_CODE = """
const log = text => __TAURI_INTERNALS__.invoke("plugin:log|log", { level: 3, message: `Planted ${text}` });
globalThis.ran = way => log(`ran ${way}`);
addEventListener("securitypolicyviolation", event => log(`blocked ${event.effectiveDirective} ${event.blockedURI}`));
const find = async (selector, accept = () => true) => {
    while (true) {
        const element = document.querySelector(selector);
        if (element !== null && accept(element)) {
            return element;
        }
        await new Promise(resolve => setTimeout(resolve, 100));
    }
};
addEventListener("load", async () => {
    const element = document.createElement("script");
    element.textContent = "ran('element')";
    const address = document.createElement("script");
    address.src = "data:text/javascript,ran('address')";
    const markup = document.createElement("div");
    markup.innerHTML = "<img src=\\"none\\" onerror=\\"ran('handler')\\">";
    document.body.append(element, address, markup);
    try {
        eval("ran('eval')");
    } catch {
        log("refused eval");
    }
    (await find("button[aria-label=Settings]")).click();
    (await find("details.licenses summary")).click();
    await find(".licenses-text", box => box.value.includes("\\ntauri 2."));
    setTimeout(() => log("done"), 2000);
});
"""


# Builds the host with the script of the test in a copy of its page.
def build_planted_host() -> None:
    shutil.rmtree(PLANTED_PAGE, ignore_errors=True)
    shutil.copytree(BUILT / "page", PLANTED_PAGE)
    (PLANTED_PAGE / SCRIPT).write_text(PLANTED_CODE, encoding="utf-8")
    text = (PLANTED_PAGE / PAGE).read_text(encoding="utf-8")

    if text.count(HEAD) != 1:
        raise ValueError(f"{PAGE} does not hold {HEAD!r} once.")

    planted = text.replace(HEAD, f'{HEAD}<script src="{SCRIPT}"></script>\n')
    (PLANTED_PAGE / PAGE).write_text(planted, encoding="utf-8")
    settings = json.dumps({"build": {"frontendDist": Path(os.path.relpath(PLANTED_PAGE, HOST)).as_posix()}})
    subprocess.run(["cargo", "build", "--release", "--locked", "--config", UNOPTIMIZED, "--target-dir",
        str(BUILT / "cargo")], cwd=HOST, env={**os.environ, "TAURI_CONFIG": settings}, check=True)


# Runs the app until its script is done, for at most RUN_SECONDS, prints its output and returns the lines of the script
# without what they start with.
def run_planted_host() -> list[str]:
    output = Path(tempfile.mkdtemp()) / "output.txt"
    deadline = time.monotonic() + RUN_SECONDS
    lines = []

    with output.open("wb") as file:
        app = subprocess.Popen([EXECUTABLE], stdin=subprocess.DEVNULL, stdout=file, stderr=subprocess.STDOUT)

    try:
        while DONE not in lines and app.poll() is None and time.monotonic() < deadline:
            time.sleep(POLL_SECONDS)
            text = output.read_text(encoding="utf-8", errors="replace")
            lines = [line.removeprefix(PLANTED) for line in text.splitlines() if line.startswith(PLANTED)]
    finally:
        app.kill()
        app.wait()

    print(output.read_text(encoding="utf-8", errors="replace"), flush=True)
    return lines


# The desktop app whose page also runs the script of the test.
class PagePolicyTests(unittest.TestCase):
    # The policy blocks every script that comes into the page as text, each once, and nothing that the page itself
    # loads: its styles, fonts and pictures, the connection to the host and the file with the licenses.
    def test_only_the_scripts_of_the_app_run(self) -> None:
        build_planted_host()
        lines = run_planted_host()
        blocked = sorted(line.removeprefix(BLOCKED) for line in lines if line.startswith(BLOCKED))
        self.assertEqual([], [line for line in lines if line.startswith(RAN)])
        self.assertIn(REFUSED, lines)
        self.assertEqual(BLOCKED_CODE, blocked)
        self.assertIn(DONE, lines)


if __name__ == "__main__":
    unittest.main(verbosity=2)
