import tempfile
from pathlib import Path

from browsers.file_checks import ALLOW, CHOOSE, EVERY_VISIT, FileChecks
from browsers.game_data_checks import LOAD_SECONDS, scroll_to_button
from browsers.loaded_game_data import ready
from browsers.page_control_reader import controls_outside_page
from browsers.planted_files import PLANTED_CONTENTS, PLANTED_FILES
from cases.locators import Locators
from desktop.setup_texts import GAME_FILES_SECTION
from driver.control import Control
from driver.session import Session
from driver.step_failure import StepFailure

# How often the check clicks on the answer at most, and the seconds for the question to close after each click.
ANSWERS = 3
CLOSE_SECONDS = 5


# The check of a later visit in Chrome, which remembers the made-up game files that the user chose on the first one.
class LaterVisitChecks(FileChecks):
    # Requires one click on the button of Setup and the answer to the question of the browser to bring both files back:
    # Setup then says that the game data is loaded, without another click. Returns whether the check passed.
    def check_loading_after_the_question(self) -> bool:
        # Chooses both files, loads the page until they need a permission and allows the app to read them.
        def steps(session: Session) -> str:
            with tempfile.TemporaryDirectory(dir=Path.home()) as folder:
                self._choose_files(session, Path(folder).resolve())
                loads = self._load_until_asked(session)
                session.actions.click(scroll_to_button(session, ALLOW, _allow_button).center)
                answers = self._answer_question(session)
                self._wait_for_data(session, "load the game data after the question")

            return f"one click on {ALLOW!r} after {loads} loads, clicks on the answer: {answers}, then: {ready()}"

        return self._passes("the game data loads after the question on a later visit", steps)

    # Writes the made-up files into the folder, chooses each in the dialog, and waits until the browser has saved both
    # and the app has loaded their data.
    def _choose_files(self, session: Session, folder: Path) -> None:
        for key, name in PLANTED_FILES.items():
            file = folder / name
            file.write_bytes(PLANTED_CONTENTS[key])
            self._choose(session, CHOOSE, file)
            self._wait_for_box(session, name, name, is_kept=True)
            self._wait(session, f"save {name} for the next visit", "a report of a saved file",
                lambda name=name: self._saves_of(name), lambda count: count > 0)

        self._wait_for_data(session, "load the game data of the chosen files")

    # Allows the files on every visit in the question of the browser, and returns how many clicks that took. Chrome can
    # ignore a click on the answer even after GUARD_SECONDS and leave its question open, so this then clicks again, as
    # a user does, and never in the page. Fails the step when the question stays open after ANSWERS clicks.
    def _answer_question(self, session: Session) -> int:
        step = "answer the question of the browser"

        for answer in range(1, ANSWERS + 1):
            self._click_in_browser(session, step, EVERY_VISIT)

            try:
                session.waits.wait_until(step, "no question", self._is_asking, lambda asks: not asks,
                    CLOSE_SECONDS)
            except StepFailure:
                continue

            return answer

        raise StepFailure(step, "no question", f"the question after {ANSWERS} clicks")

    # Whether the question of the browser is open.
    def _is_asking(self) -> bool:
        window = self._browser.driver.window_controls.read_controls()
        return any(control.name == EVERY_VISIT for control in controls_outside_page(window))

    # Waits until Setup says that the game data is loaded.
    def _wait_for_data(self, session: Session, step: str) -> None:
        session.waits.wait_until(step, ready(), lambda: Locators(session.read_controls()).named(ready()), bool,
            LOAD_SECONDS)


# The button of Setup that asks for the permission. A toast has a button of the same name. Fails the step unless the
# section about the game files has exactly one.
def _allow_button(page: Control) -> Control:
    found = [control for section in Locators(page).named(GAME_FILES_SECTION)
        for control in Locators(section).buttons(ALLOW)]

    if len(found) != 1:
        raise StepFailure(f"find {ALLOW!r} on Setup", "one button", f"{len(found)}")

    return found[0]
