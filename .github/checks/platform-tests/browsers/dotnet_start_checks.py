from __future__ import annotations

import functools
import threading
from collections.abc import Callable, Mapping
from dataclasses import replace
from typing import TextIO

from browsers.browser_target import BrowserTarget
from browsers.checked_session import passes
from browsers.dotnet_fault import DotnetFault
from browsers.faulty_dotnet_handler import FaultyDotnetHandler
from browsers.file_request import FileRequest
from browsers.page_loads import PageLoads
from browsers.page_toasts import LATE_TOAST, NOT_LOADED_TOAST, page_toasts
from browsers.start_limits import STEP_SECONDS
from driver.app_process import AppProcess
from driver.clock import Clock
from driver.error_log import ENTRY_END
from driver.session import Session

# The seconds after the start of the app in which it shows no toast about a late .NET, and those after them in which it
# does. The app shows it after 60 seconds. The first ones end well before, because a check can see the start late.
EARLY_SECONDS = 40
LATE_SECONDS = 40

# The seconds in which a second toast about the same failure would come.
HOLD_SECONDS = 5


# The checks of what the app tells the user when its .NET does not start, in one real browser, each in a session of its
# own. Each prints its verdict to the output with what it saw and returns whether it passed.
class DotnetStartChecks:
    # Checks the target that target_of makes for a handler of the test server, measures time with the clock and prints
    # to the output.
    def __init__(self, target_of: Callable[[Callable[..., FaultyDotnetHandler]], BrowserTarget], clock: Clock,
        output: TextIO) -> None:
        self._target_of = target_of
        self._clock = clock
        self._output = output

    # Runs every check and returns whether all passed.
    def run(self) -> bool:
        return all([self.check_refused_file(), self.check_broken_connection(), self.check_late_start()])

    # Requires the one toast about a file that did not load when the server refuses the script that starts .NET.
    def check_refused_file(self) -> bool:
        return self._check_failure("the app tells of a .NET that the server refuses", DotnetFault.REFUSED)

    # Requires the same toast when the connection breaks in the middle of the WebAssembly file of .NET.
    def check_broken_connection(self) -> bool:
        return self._check_failure("the app tells of a .NET whose download breaks", DotnetFault.BROKEN)

    # Requires the toast about a late .NET a minute after the start of the app and not before, and that it goes once
    # .NET runs. Lets the minute pass, because the timer of a page in a real browser cannot be shortened from
    # outside the page.
    def check_late_start(self) -> bool:
        released = threading.Event()
        browser = self._target(DotnetFault.LATE, released, _StartingApp)

        # Waits for the toast, lets .NET start and waits until the toast is gone.
        def steps(session: Session) -> str:
            start = "let .NET start late"
            begun = self._clock.now()
            session.waits.hold("hold back .NET", "no toast", lambda: page_toasts(session.read_controls()),
                lambda toasts: toasts == [], EARLY_SECONDS)
            self._wait_for_toasts(session, "hold back .NET for a minute", [LATE_TOAST], LATE_SECONDS)
            shown = self._clock.now() - begun
            released.set()
            PageLoads(browser.reports, self._clock).wait_for_dotnet(session, start)
            self._wait_for_toasts(session, start, [], STEP_SECONDS)
            return f"the toast {LATE_TOAST} {shown:.1f} s after the start of the app, and none once .NET ran"

        return passes("the app tells of a late .NET until it runs", browser.target, self._clock, self._output, steps)

    # Requires the toast about a file that did not load, as the only one, and an error that the page reports.
    def _check_failure(self, name: str, fault: DotnetFault) -> bool:
        released = threading.Event()
        browser = self._target(fault, released, _FailingStart)

        # Lets the fault happen, and waits for the toast and the error.
        def steps(session: Session) -> str:
            released.set()
            self._wait_for_toasts(session, "let .NET fail", [NOT_LOADED_TOAST], STEP_SECONDS)
            errors = session.waits.wait_until("let .NET fail", "an error that the page reports",
                browser.reports.errors, bool, STEP_SECONDS)
            session.waits.hold("let .NET fail", "one toast", lambda: page_toasts(session.read_controls()),
                lambda toasts: toasts == [NOT_LOADED_TOAST], HOLD_SECONDS)
            return f"the toast {NOT_LOADED_TOAST}, and first the error {errors[0].split(ENTRY_END)[0]!r}"

        return passes(name, browser.target, self._clock, self._output, steps)

    # The target whose server has the fault and answers for its file only once released is set. Its app is of the type,
    # so that the evidence of a failure tells the requests for that file.
    def _target(self, fault: DotnetFault, released: threading.Event, app_type: type[_StartingApp]) -> BrowserTarget:
        requests: list[FileRequest] = []
        browser = self._target_of(functools.partial(FaultyDotnetHandler, fault, released, requests))
        return replace(browser, target=replace(browser.target, app=app_type(browser.target.app, requests)))

    # Waits until the page shows the toasts and no other.
    def _wait_for_toasts(self, session: Session, step: str, toasts: list[list[str]], seconds: float) -> None:
        session.waits.wait_until(step, f"the toasts {toasts}", lambda: page_toasts(session.read_controls()),
            lambda shown: shown == toasts, seconds)


# An app whose logs also tell each request of the browser for the file of .NET that the test server has a fault for.
class _StartingApp(AppProcess):
    # Starts and stops the app, and reads the requests that the server adds.
    def __init__(self, app: AppProcess, requests: list[FileRequest]) -> None:
        self._app = app
        self._requests = requests

    # AppProcess: starts the app.
    def start(self) -> None:
        self._app.start()

    # AppProcess: whether the app still runs.
    def is_running(self) -> bool:
        return self._app.is_running()

    # AppProcess: the errors of the app.
    def new_errors(self) -> tuple[str, ...]:
        return self._app.new_errors()

    # AppProcess: the output of the app and the requests.
    def logs(self) -> Mapping[str, str]:
        requests = "\n".join(map(str, self._requests)) or "The browser did not ask for it."
        return {**self._app.logs(), "the test server on the file of .NET that it has a fault for": requests}

    # AppProcess: stops the app.
    def stop(self) -> None:
        self._app.stop()


# An app whose .NET fails to start on purpose. The errors of that fail no step, and logs still holds them. An error of
# the app itself shows a toast of its own.
class _FailingStart(_StartingApp):
    # AppProcess: no error, because this app expects each of them.
    def new_errors(self) -> tuple[str, ...]:
        return ()
