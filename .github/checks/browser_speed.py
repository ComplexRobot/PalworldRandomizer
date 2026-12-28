# Usage: python3 -B browser_speed.py <folder with the page of the base> <commit of the base> <folder with the page>
# Compares how fast the browser app starts with how fast the base starts, as start_speed.py says: the time from the
# opening of its address until the whole UI shows, in headless Chromium. Each start is a first visit, in a browser
# context of its own, so it holds the reload that isolates the page. Judges the time by the rule FastestStarts. Fails
# also when an app does not start within START_SECONDS. Needs the folder platform-tests on the PYTHONPATH.
import os
import sys
import time
from contextlib import closing
from pathlib import Path

from browser_app import PAGE_STATE, STARTED
from browser_chromium import TEMP, Chromium
from browser_page import Page
from browsers.publication_server import PublicationServer
from browsers.start_limits import START_SECONDS
from report import fail
from start_speed import BASE, CHANGED, UI, FastestStarts, StartComparison, print_start

# The seconds after the end of a page, so that the end takes no processor time from the next start.
PAUSE_SECONDS = 0.5

# The margin in milliseconds. In 68 comparisons of an app with itself, on four machines of GitHub, the times of a round
# differed by 33 at most.
MARGINS = {UI: 60}

# Run before every document: keeps when the app first runs, in milliseconds since 1970.
STARTED_AT = "globalThis.browserCheckStartedAt"
RECORD_START = f"""new MutationObserver((_, observer) => {{
    if ({STARTED}) {{
        observer.disconnect();
        {STARTED_AT} = performance.timeOrigin + performance.now();
    }}
}}).observe(document, {{ subtree: true, childList: true, attributes: true }});"""


# One of the two compared apps, by the name that the log gives it and the address of its page.
class App:
    # Keeps the browser, the name and the address.
    def __init__(self, chromium, name, address):
        self._chromium = chromium
        self._name = name
        self._address = address

    # Opens the page of the app, waits until the app runs and closes the page. Prints when the whole UI showed and
    # returns that as the milliseconds after the launch by the name of the phase.
    def start(self, label):
        with closing(Page(self._chromium, RECORD_START)) as page:
            launched = time.time() * 1000
            page.open(self._address)

            if not page.waits_for(f"{STARTED_AT} !== undefined", True, START_SECONDS):
                fail(f"The {self._name} app did not show its whole UI within {START_SECONDS} s, with the page "
                    f"{page.described(PAGE_STATE)}")

            phases = {UI: page.value(STARTED_AT) - launched}

        time.sleep(PAUSE_SECONDS)
        print_start(label, self._name, phases)
        return phases


# Compares the app of the base, which the commit names, with the changed one, each on a web server of its own.
def main(base_folder, commit, changed_folder):
    chromium = Chromium(os.path.join(TEMP, "chromium-speed.txt"))
    servers = [PublicationServer(Path(folder)) for folder in (base_folder, changed_folder)]

    try:
        base, changed = (App(chromium, name, server.address) for name, server in zip((BASE, CHANGED), servers))
        StartComparison([UI], FastestStarts(MARGINS)).run(base, changed, commit)
    finally:
        chromium.stop()

        for server in servers:
            server.stop()


if __name__ == "__main__":
    main(*sys.argv[1:])
