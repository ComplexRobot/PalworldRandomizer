from typing import TextIO

from browsers.browser_target import BrowserTarget
from browsers.checked_session import passes
from browsers.page_loads import PageLoads
from browsers.start_limits import START_SECONDS
from driver.clock import Clock
from driver.session import Session

# The seconds for which the test server holds back the script of the service worker before check_hard_reload. The first
# page finishes loading in them, before it reloads itself. Chrome keeps only a page that finished loading in its
# back/forward cache, and shows it again after a hard reload.
WORKER_SECONDS = 1


# The checks of the app's start in one real browser, each in a session of its own. Each prints its verdict to the output
# with what it saw and returns whether it passed.
class StartChecks:
    # Checks the target, measures time with the clock and prints to the output.
    def __init__(self, browser: BrowserTarget, clock: Clock, output: TextIO) -> None:
        self._browser = browser
        self._loads = PageLoads(browser.reports, clock)
        self._clock = clock
        self._output = output

    # Loads the page again with the keys of the hard reload, which takes the service worker from the page, and requires
    # one more load with it, which alone makes a page cross-origin isolated, the text box of the app and its .NET.
    def check_hard_reload(self) -> bool:
        # Loads the page again and returns the loads.
        def steps(session: Session) -> str:
            self._loads.reload(session, self._browser.driver.hard_reload)
            return str(self._loads)

        return passes("the app starts after a hard reload", self._browser.target, self._clock, self._output, steps)

    # Requires the app, which started in a browser that blocks the storage, to show the toast that the driver
    # names.
    def check_blocked_storage(self) -> bool:
        # Waits for the toast, and returns the loads and its title.
        def steps(session: Session) -> str:
            title = self._browser.driver.blocked_storage_title
            session.waits.wait_until("start with blocked storage", f"the toast {title!r}",
                lambda: [control.name for control in session.read_controls().walk()],
                lambda names: title in names, START_SECONDS)
            return f"{self._loads}; the toast {title!r}"

        return passes("the app starts with blocked storage", self._browser.target, self._clock, self._output, steps)
