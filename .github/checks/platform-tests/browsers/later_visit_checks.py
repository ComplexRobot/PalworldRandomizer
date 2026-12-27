import tempfile
from pathlib import Path

from browsers.file_buttons import choose_file
from browsers.file_checks import ALLOW, EVERY_VISIT, FileChecks
from browsers.game_data_checks import scroll_to_button, wait_for_text
from browsers.loaded_game_data import ready
from browsers.page_control_reader import controls_outside_page
from browsers.start_limits import LOAD_SECONDS
from browsers.written_files import write_files
from cases.locators import only
from desktop.setup_texts import GAME_FILES_SECTION, section_controls
from driver.control import Control
from driver.role import Role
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
                self._choose_files(session, folder)
                loads = self._load_until_asked(session)
                session.actions.click(scroll_to_button(session, ALLOW, _allow_button).center)
                answers = self._answer_question(session)
                wait_for_text(session, "load the game data after the question", ready(), LOAD_SECONDS)

            return f"one click on {ALLOW!r} after {loads} loads, clicks on the answer: {answers}, then: {ready()}"

        return self._passes("the game data loads after the question on a later visit", steps)

    # Writes the made-up files into the folder, chooses each in the dialog, and waits until the browser has saved both
    # and the app has loaded their data.
    def _choose_files(self, session: Session, folder: str) -> None:
        for name, file in write_files(folder).items():
            choose_file(session, self._dialog, file)
            self._wait_for_box(session, name, name, is_kept=True)
            self._wait_for_save(session, name, 0)

        wait_for_text(session, "load the game data of the chosen files", ready(), LOAD_SECONDS)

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


# The button of Setup that asks for the permission. A toast has a button of the same name. Fails the step unless the
# section about the game files has exactly one.
def _allow_button(page: Control) -> Control:
    return only([control for control in section_controls(page, GAME_FILES_SECTION)
        if (control.role, control.name) == (Role.BUTTON, ALLOW)], f"find {ALLOW!r} on Setup", "one button")
