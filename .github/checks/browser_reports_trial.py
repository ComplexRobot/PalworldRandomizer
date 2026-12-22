# Trial only: loads the served page with the report script in Chromium, presses keys through DevTools and prints what the
# page reported and what PageKeyObserver measured of each key. Then makes the page throw, and fails on its errors.
import sys
import time

from browser_subpath import START_SECONDS, STARTED, Chromium, Page
from browsers.page_key_observer import PageKeyObserver
from browsers.page_reports import PageReports
from browsers.publication_server import PUBLICATION
from browsers.reporting_server import REPORT_SCRIPTS, reporting_server
from driver.clock import Clock
from driver.key import Key

CONTROL = {"key": "Control", "code": "ControlLeft", "windowsVirtualKeyCode": 17}
CONTROL_MODIFIER = 2


# Presses Control and the key through DevTools.
def press(page, key, code, number):
    last = {"key": key, "code": code, "windowsVirtualKeyCode": number, "modifiers": CONTROL_MODIFIER}
    page.send("Input.dispatchKeyEvent", {"type": "rawKeyDown", "modifiers": CONTROL_MODIFIER, **CONTROL})
    page.send("Input.dispatchKeyEvent", {"type": "rawKeyDown", **last})
    page.send("Input.dispatchKeyEvent", {"type": "keyUp", **last})
    page.send("Input.dispatchKeyEvent", {"type": "keyUp", **CONTROL})


def main():
    reports = PageReports()
    server = reporting_server(PUBLICATION, REPORT_SCRIPTS, reports)
    chromium = Chromium()

    try:
        page = Page(chromium)
        page.open(server.address)
        print("started:", page.waits_for(STARTED, True, START_SECONDS))
        print("scripts:", page.value("[...document.scripts].map(script => script.src)"))
        print("isolated:", page.value("crossOriginIsolated"))
        print("errors before:", reports.errors())
        observer = PageKeyObserver(reports, Clock(), lambda: "1 browser tab", frozenset())
        print("Control+1:", observer.observe((Key.CONTROL, "1"), lambda: press(page, "1", "Digit1", 49)))
        print("Control+J:", observer.observe((Key.CONTROL, "j"), lambda: press(page, "j", "KeyJ", 74)))
        page.value("void setTimeout(() => { throw new Error('planted throw'); })")
        page.value("void setTimeout(() => { Promise.reject(new Error('planted rejection')); })")
        page.value("localStorage.setItem('Palworld-Randomizer/error-log.txt', 'planted log entry')")
        time.sleep(3)
        print("reports:", *reports.all(), sep="\n  ")
        print("requests outside the publication:", [path for path in server.paths if "page-reports" in path][:4])

        for error in reports.errors():
            print(f"::error title=The page reported an error::{error.splitlines()[0]}")
    finally:
        chromium.stop()
        server.stop()

    return 1 if reports.errors() else 0


sys.exit(main())
