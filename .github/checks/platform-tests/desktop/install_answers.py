from pathlib import Path

from cases.case_context import CaseContext
from cases.language_cases import open_language_list
from desktop.held_proxy import HeldProxy
from driver.app_data import DOTNET_VERSION, dotnet_folder
from driver.clock import Clock
from driver.key import Key
from driver.repeated_event import RepeatedEvent
from driver.step_failure import StepFailure

# The seconds between two looks at the files of the app.
LOOK_SECONDS = 0.005

# The seconds after which the test presses the keys again, because the system can lose a key.
REPEAT_SECONDS = 1


# The time of a key press, and the time at which the app had saved what it chose.
type Answer = tuple[float, float]


# The part of the time from start to end that the app took for its longest answer, from 0 to 1.
def longest_part(answers: list[Answer], start: float, end: float) -> float:
    return max(min(saved, end) - max(pressed, start) for pressed, saved in answers) / (end - start)


# Chooses the language of the app again and again by the keys while the app installs .NET, and measures how long the app
# leaves a key without an answer. Each choice makes the app save its settings. The test reads only the times of files
# meanwhile, because on a busy computer a read of the controls takes longer than the work that it should measure.
class InstallAnswers:
    # Presses keys in the app of the steps, whose download the proxy holds and which saves its settings in the file.
    def __init__(self, steps: CaseContext, proxy: HeldProxy, settings: Path, clock: Clock) -> None:
        self._steps = steps
        self._proxy = proxy
        self._settings = settings
        self._clock = clock
        self._before = _dotnet_folders()

        # The time in which the app unpacked .NET, once it is over.
        self._unpacking: tuple[float, float] | None = None

    # Lets the app download .NET, and chooses the language until the app saves the first file of it. Returns the part of
    # the time from the last byte of the download to that file which the app took for its longest answer.
    def measure(self, limit_seconds: float) -> float:
        deadline = self._clock.now() + limit_seconds
        open_language_list(self._steps)
        self._choose(deadline)
        self._proxy.release()
        answers: list[Answer] = []

        while self._unpacking is None:
            answers.append(self._choose(deadline))

        start, end = self._unpacking
        part = longest_part(answers, start, end)
        print(f"The app unpacked .NET in {end - start:.2f} s, and its longest answer took {part:.0%} of that time.")
        return part

    # Chooses the language that has the keys in the open list, which closes the list, and opens the list again. Returns
    # the time of the choice and that at which the app saved it.
    def _choose(self, deadline: float) -> Answer:
        # Presses Enter in the list and on the language button, which has the keys once the list is closed.
        def press() -> None:
            self._steps.actions.press_keys(Key.ENTER)
            self._steps.actions.press_keys(Key.ENTER)

        presses = RepeatedEvent(self._clock, press, REPEAT_SECONDS)
        before = _change_time(self._settings)
        start = self._clock.now()

        while _change_time(self._settings) in (before, None):
            if self._clock.now() > deadline:
                raise StepFailure("choose a language during the installation", "a change of the settings", "none")

            presses.send()
            self._look_for_dotnet()
            self._clock.sleep(LOOK_SECONDS)

        return start, self._clock.now()

    # Notes the time in which the app unpacked .NET when the app has a new folder of .NET for the first time.
    def _look_for_dotnet(self) -> None:
        if self._unpacking is None and _dotnet_folders() - self._before:
            self._unpacking = self._proxy.last_arrival, self._clock.now()


# The folders of each .NET that the app installs or installed.
def _dotnet_folders() -> set[Path]:
    return {path for path in (dotnet_folder() / DOTNET_VERSION).glob("*") if path.is_dir()}


# The time at which the file changed, or None while it is missing. On Windows this read, unlike one of the text, leaves
# the app free to put another file in its place.
def _change_time(path: Path) -> int | None:
    try:
        return path.stat().st_mtime_ns
    except FileNotFoundError:
        return None
