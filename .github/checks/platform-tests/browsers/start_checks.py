from collections.abc import Callable
from typing import TextIO

from browsers.browser_app import START_LIMIT_SECONDS
from browsers.browser_target import BrowserTarget
from browsers.page_report import PageReport
from browsers.report_kind import ReportKind
from cases.shortcut import chord_text
from driver.clock import Clock
from driver.driver_error import DriverError
from driver.role import Role
from driver.session import Session
from driver.step_failure import StepFailure

# The seconds for which the test server holds back the script of the service worker before check_hard_reload. The first
# page finishes loading in them, before it reloads itself. Chrome keeps only a page that finished loading in its
# back/forward cache, and shows it again after a hard reload.
WORKER_SECONDS = 1

# The title of the toast with which the app tells that the browser does not let .NET run.
BLOCKED_TITLE = "The browser blocks a part of the app"


# The checks of the app's start in one real browser, each in a session of its own. Each prints its verdict to the output
# with what it saw and returns whether it passed.
class StartChecks:
    # Checks the target, measures time with the clock and prints to the output.
    def __init__(self, browser: BrowserTarget, clock: Clock, output: TextIO) -> None:
        self._browser = browser
        self._clock = clock
        self._output = output

    # Presses the keys of the hard reload in the started app, which takes the service worker from the page, and requires
    # one more load with it, which alone makes a page cross-origin isolated, and the text box of the app. The app has
    # started once its .NET has loaded too. In Firefox a press before that can leave .NET with an AbortError in the page
    # that goes away.
    def check_hard_reload(self) -> bool:
        # Waits for .NET, presses the keys, waits for the load and the text box, and returns the loads.
        def steps(session: Session) -> str:
            session.waits.wait_until("load .NET", "a page whose .NET has loaded",
                lambda: any(report.kind == ReportKind.DOTNET_LOADED for report in self._browser.reports.all()),
                lambda loaded: loaded, START_LIMIT_SECONDS)
            keys = self._browser.driver.hard_reload
            before = self._isolated_loads()
            session.actions.press_keys(*keys)
            session.waits.wait_until(f"press {chord_text(keys)}",
                f"{before + 1} loads that are cross-origin isolated, and a text box",
                lambda: (self._isolated_loads(), self._shows_text_box(session)),
                lambda state: state == (before + 1, True), START_LIMIT_SECONDS)
            return self._loads()

        return self._passes("the app starts after a hard reload", steps)

    # Requires the app, which started in a browser that blocks the storage, to show the toast that the driver
    # names.
    def check_blocked_storage(self) -> bool:
        # Waits for the toast, and returns the loads and its title.
        def steps(session: Session) -> str:
            title = self._browser.driver.blocked_storage_title or BLOCKED_TITLE
            session.waits.wait_until("start with blocked storage", f"the toast {title!r}",
                lambda: [control.name for control in session.read_controls().walk()],
                lambda names: title in names, START_LIMIT_SECONDS)
            return f"{self._loads()}; the toast {title!r}"

        return self._passes("the app starts with blocked storage", steps)

    # The loads of the page since the start of the app, oldest first.
    def _starts(self) -> list[PageReport]:
        return [report for report in self._browser.reports.all() if report.kind == ReportKind.STARTED]

    # How many of the loads are cross-origin isolated.
    def _isolated_loads(self) -> int:
        return sum(report.isolated for report in self._starts())

    # The loads in words.
    def _loads(self) -> str:
        return "; ".join(map(str, self._starts()))

    # Whether the page shows a text box.
    def _shows_text_box(self, session: Session) -> bool:
        return any(control.role == Role.TEXT_BOX for control in session.read_controls().walk())

    # Runs the steps in a session of the name, prints the verdict and returns whether they passed.
    def _passes(self, name: str, steps: Callable[[Session], str]) -> bool:
        try:
            with Session(name, self._browser.target, self._clock, self._output) as session:
                seen = steps(session)
        except (StepFailure, DriverError) as failure:
            print(f"FAIL {name}: {failure}", file=self._output)
            return False

        print(f"PASS {name}: {seen}", file=self._output)
        return True
