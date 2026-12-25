from browsers.page_control_reader import shows_text_box
from browsers.page_reports import PageReports
from browsers.report_kind import ReportKind
from browsers.start_limits import DOTNET_SECONDS, RELOAD_SECONDS
from cases.shortcut import Chord, chord_text
from driver.clock import Clock
from driver.session import Session


# The loads of the app's page in a browser since the start of the app, as the page reported them.
class PageLoads:
    # Reads the loads from the reports and measures time with the clock.
    def __init__(self, reports: PageReports, clock: Clock) -> None:
        self._reports = reports
        self._clock = clock

    # The loads in words, oldest first.
    def __str__(self) -> str:
        return "; ".join(map(str, self._reports.starts()))

    # Presses the keys, with which the browser loads the page again, in the started app, and requires one more load that
    # is cross-origin isolated and the text box of the app within RELOAD_SECONDS, and then .NET in that load. The app
    # has started once its .NET has loaded too. In Firefox a press before that can leave .NET with an AbortError in the
    # page that goes away. Prints the seconds that the app and then its .NET took, and first those that the .NET of the
    # page before the press took from this call on.
    def reload(self, session: Session, keys: Chord) -> None:
        begun = self._clock.now()
        self._wait_for_dotnet(session, "load .NET")
        print(f"Before {chord_text(keys)}, .NET had loaded {self._clock.now() - begun:.1f} s after the tests began to "
            "wait for it in the started app.", flush=True)
        before = self._isolated_loads()
        session.actions.press_keys(*keys)
        pressed = self._clock.now()
        session.waits.wait_until(f"press {chord_text(keys)}",
            f"{before + 1} loads that are cross-origin isolated, and a text box",
            lambda: (self._isolated_loads(), shows_text_box(session.read_controls())),
            lambda state: state == (before + 1, True), RELOAD_SECONDS)
        shown = self._clock.now()
        self._wait_for_dotnet(session, f"load .NET after {chord_text(keys)}")
        print(f"The app started again {shown - pressed:.1f} s after {chord_text(keys)}, and its .NET had loaded "
            f"{self._clock.now() - shown:.1f} s later.", flush=True)

    # Waits until the .NET of the newest load has loaded.
    def _wait_for_dotnet(self, session: Session, step: str) -> None:
        session.waits.wait_until(step, "a page whose .NET has loaded", self._newest_has_dotnet, lambda loaded: loaded,
            DOTNET_SECONDS)

    # Whether the .NET of the newest load has loaded.
    def _newest_has_dotnet(self) -> bool:
        newest = self._reports.starts()[-1].load
        return any(report.kind == ReportKind.DOTNET_LOADED and report.load == newest for report in self._reports.all())

    # How many of the loads are cross-origin isolated.
    def _isolated_loads(self) -> int:
        return sum(report.isolated for report in self._reports.starts())
