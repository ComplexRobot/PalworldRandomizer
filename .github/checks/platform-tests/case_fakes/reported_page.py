from browsers.key_codes import key_codes
from browsers.page_reports import PageReports
from browsers.report_kind import ReportKind
from case_fakes.passing_input_device import PassingInputDevice
from case_fakes.simulated_app import SimulatedApp
from case_fakes.simulated_browser import SimulatedBrowser
from cases.panel_cases import SPACE
from driver.key import Key
from fakes.page_messages import PageMessages


# Passes the input on to the simulated browser, and sends the reports the messages that the report script would send
# from the app's page for each key: nothing for a key the browser kept, and nothing while the page has no focus.
class ReportedPage(PassingInputDevice):
    # Watches the app's page in the browser.
    def __init__(self, browser: SimulatedBrowser, app: SimulatedApp, reports: PageReports) -> None:
        super().__init__(browser)
        self._browser = browser
        self._app = app
        self._reports = reports
        self._messages = PageMessages()
        self._presses = 0

    # InputDevice: passes the press on, and reports the keydown unless the browser kept it, then a lost focus.
    def press_key(self, key: Key | str) -> None:
        focused_before = self._focused()
        seen = self._browser.observe((key,), lambda: self._browser.press_key(key))

        if not focused_before:
            return

        if seen.page_received is not False:
            self._presses += 1
            self._report(ReportKind.KEY_DOWN, Press=self._presses, Code=_code(key))
            self._report(ReportKind.KEY_DECIDED, Press=self._presses, Canceled=seen.browser_handled is False)

        if not self._focused():
            self._report(ReportKind.FOCUS_LOST)

    # InputDevice: passes the release on, and reports the keyup.
    def release_key(self, key: Key | str) -> None:
        super().release_key(key)

        if self._focused():
            self._report(ReportKind.KEY_UP, Code=_code(key))

    # Whether the page has the keyboard focus.
    def _focused(self) -> bool:
        return self._app.has_focus

    # Sends the reports the next message.
    def _report(self, kind: ReportKind, **fields: object) -> None:
        self._reports.receive(self._messages.next(kind, **fields))


# The code that a browser gives the key. key_codes knows none for Space, which is part of no shortcut.
def _code(key: Key | str) -> str:
    return "Space" if key == SPACE else key_codes(key)[0]
