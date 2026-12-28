from collections.abc import Callable
from pathlib import Path

from desktop.setup_texts import LOADING, READY, holds_each, setup_texts
from driver.clock import Clock
from driver.session import Session
from driver.step_failure import StepFailure
from made_up_game_files import GAME_VERSION, LATER_VERSION, archive_with_icons

FIRST_CHOICE = "choose an archive with many icons"
SECOND_CHOICE = "choose another archive during the loading"

# What Setup says once the data of each archive is loaded.
FIRST_READY, NEWEST_READY = READY.format(GAME_VERSION), READY.format(LATER_VERSION)

# The seconds for which the result of the newest files has to stay.
HOLD_SECONDS = 3


# Writes the archives of the first and of the second choice, each with as many icons as the count says. The loading of
# the first one then lasts until the second choice, and that of the second one ends last also in an app that goes on
# with both, so that the wait for its end sees each result of the first one.
def write_archives(first: Path, newest: Path, icon_count: int) -> None:
    first.write_bytes(archive_with_icons(GAME_VERSION, icon_count))
    newest.write_bytes(archive_with_icons(LATER_VERSION, icon_count))


# What Setup has to say while the user chooses a second archive during the loading of the first one, in the desktop app
# and in a browser. The test makes both choices itself.
class NewestFiles:
    # Reads Setup in the session and takes the time from the clock. Each loading may last limit_seconds.
    def __init__(self, session: Session, clock: Clock, limit_seconds: float) -> None:
        self._session = session
        self._clock = clock
        self._limit_seconds = limit_seconds
        self._began = 0.0

    # Waits after the first choice until Setup says that the app loads the data. Fails the step when it already says
    # that the loading is over.
    def wait_for_loading(self) -> None:
        names, _ = self._wait_for_any(FIRST_CHOICE, LOADING, FIRST_READY)
        self._began = self._clock.now()

        if not holds_each(names, (LOADING,)):
            raise self.ended_early()

    # Fails the step when the loading of the first archive is over before the second choice.
    def require_loading(self) -> None:
        if not holds_each(self._texts(), (LOADING,)):
            raise self.ended_early()

    # The failure of a test in which the loading of the first archive was over before the second choice.
    def ended_early(self) -> StepFailure:
        return StepFailure(SECOND_CHOICE,
            "a loading of the first archive that lasts until then, so the archives of the test need more icons",
            f"the end of the loading at most {self._clock.now() - self._began:.1f} seconds after Setup told of it")

    # Waits after the second choice until Setup says that the data of the newest files is loaded, and requires it to
    # stay. Fails the step when the app takes the result of the first archive, which Setup can say for a moment only and
    # has_counted tells of for longer. Returns how long the choice and the loading took.
    def wait_for_newest(self, has_counted: Callable[[], bool]) -> str:
        chosen = self._clock.now()
        names, counted = self._wait_for_any(SECOND_CHOICE, NEWEST_READY, FIRST_READY, has_counted=has_counted)
        loaded = self._clock.now()

        if counted or not holds_each(names, (NEWEST_READY,)):
            raise StepFailure(SECOND_CHOICE, "no result of the first archive, because only the newest files count",
                f"the version {GAME_VERSION} as loaded")

        self._session.waits.hold(SECOND_CHOICE, f"{NEWEST_READY!r} on Setup", self._texts,
            lambda names: holds_each(names, (NEWEST_READY,)), HOLD_SECONDS)
        return (f"The second choice came {chosen - self._began:.1f} s after the first loading began, "
            f"and the second loading ended {loaded - chosen:.1f} s later.")

    # Waits until Setup says one of the texts or has_counted returns true, and returns what Setup says then and what
    # has_counted returned. The wait reads both, so that it goes on after a read of either that the system refused.
    def _wait_for_any(self, step: str, *texts: str,
        has_counted: Callable[[], bool] = lambda: False) -> tuple[list[str], bool]:
        return self._session.waits.wait_until(step, f"{texts[0]!r} on Setup", lambda: (self._texts(), has_counted()),
            lambda state: state[1] or any(holds_each(state[0], (text,)) for text in texts), self._limit_seconds)

    # The names of the controls in the section about the game files.
    def _texts(self) -> list[str]:
        return setup_texts(self._session.read_controls())
