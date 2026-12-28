import re
import tempfile
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path
from typing import TextIO

from browsers.browser_target import BrowserTarget
from browsers.checked_session import passes
from browsers.file_buttons import CHOOSE
from browsers.file_drops import drop_file
from browsers.game_data_checks import wait_for_text
from browsers.loaded_game_data import ready
from browsers.page_toasts import page_toasts
from browsers.planted_files import PLANTED_FILES
from browsers.start_limits import LOAD_SECONDS, STEP_SECONDS
from browsers.written_files import write_files
from cases.case_context import CaseContext
from cases.date_cases import NAME_LABEL
from cases.geometry import intersection, right
from cases.messages import close_messages
from cases.settings_page import scroll_to_button, scroll_to_text_box
from cases.shortcuts import TAB_MODIFIERS
from cases.supplies import Supplies
from cases.target_profile import TargetProfile
from drag_source import SIZE
from driver.clock import Clock
from driver.session import Session
from driver.step_failure import StepFailure
from system_drag import INSET

# The most CSS pixels that the page is wide, which is also the width that the check asks for the window, and the height
# of the window in pixels of the screen.
WIDTH = 380
HEIGHT = 680

# The keys that enlarge the page and give it its own size again, beside the modifier of the tabs.
ENLARGE_KEY = "="
OWN_SIZE_KEY = "0"

# How often the check enlarges the page at most. Each browser enlarges it to more than twice its size in as many steps.
MOST_ENLARGEMENTS = 7

# Where the page tells the width of its window in its state.
PAGE_WIDTH = re.compile(r"in its window of (\d+)x")

# The step that makes the page narrow.
MAKE_NARROW = "make the page as wide as on a phone"

# The pixels by which the system may miss a side of a control in an enlarged page.
ROUNDING = 2


# The check of Setup in one real browser whose page is as wide as on a phone.
class PhoneChecks:
    # Checks the target, whose browser remembers no files at first, as the cases on the target of the profile with the
    # supplies do. Waits on the clock and prints to the output.
    def __init__(self, browser: BrowserTarget, profile: TargetProfile, supplies: Supplies, clock: Clock,
        output: TextIO) -> None:
        self._browser = browser
        self._profile = profile
        self._supplies = supplies
        self._clock = clock
        self._output = output

    # Requires the page to reach over no side of the window, before and after the loading, the wheel to reach the button
    # of each file and the last control of Setup, which is the example of a file name, and the game data to load from
    # files that the user drops there. Returns whether the check passed.
    def check_setup(self) -> bool:
        # Makes the page narrow, goes through it and drops both files on the way.
        def steps(session: Session) -> str:
            width = self._make_narrow(session)
            context = CaseContext(session, self._profile, self._supplies)
            session.waits.wait_until("start without files", "a message about each file",
                lambda: page_toasts(session.read_controls()), lambda toasts: len(toasts) == len(PLANTED_FILES),
                STEP_SECONDS)
            close_messages(session, STEP_SECONDS)
            _require_sides(session, MAKE_NARROW)

            with tempfile.TemporaryDirectory(dir=Path.home()) as folder:
                for file in write_files(folder).values():
                    scroll_to_button(context, f"{CHOOSE} {file.name}")
                    self._drop_beside(session, file)

                wait_for_text(session, "load the game data", ready(), LOAD_SECONDS)

            _require_sides(session, "load the game data")

            # The message that the files work closes by itself. Until then it covers the page, and Safari does not
            # scroll the page below it.
            session.waits.wait_until("wait for the end of the messages", "no message",
                lambda: page_toasts(session.read_controls()), lambda toasts: not toasts, STEP_SECONDS)
            scroll_to_text_box(context, NAME_LABEL)
            return f"a page {width} pixels wide, in a window {session.read_window().bounds.width:.0f} wide"

        return passes("Setup works at the size of a phone", self._browser.target, self._clock, self._output, steps)

    # Makes the page at most WIDTH pixels wide and returns its width. Enlarges the page where the browser allows no
    # window so narrow.
    def _make_narrow(self, session: Session) -> int:
        self._shrink_window(session)
        width = self._page_width()
        return width if width <= WIDTH else self._enlarge_page(session)

    # Asks the browser for a window WIDTH wide, and waits until the window is as narrow as the browser allows. Gives it
    # its size back at the end of the session, because the next window of Safari takes over the size.
    def _shrink_window(self, session: Session) -> None:
        place = self._browser.driver.place_window
        before = session.read_window().bounds
        session.defer(lambda: place(before))
        place(replace(before, left=0, width=WIDTH, height=HEIGHT))
        session.waits.wait_until(MAKE_NARROW, f"a window at rest, less wide than {before.width} or at most {WIDTH}",
            lambda: (session.read_window().bounds, session.read_window().bounds),
            lambda looks: looks[0] == looks[1] and (looks[0].width < before.width or looks[0].width <= WIDTH),
            STEP_SECONDS)

    # Enlarges the page until it is at most WIDTH pixels wide, and returns its width. Fails the step with the width when
    # the page stays wider. Gives the page its own size back at the end of the session, because Safari keeps the size
    # for the next page of the server.
    def _enlarge_page(self, session: Session) -> int:
        modifier = TAB_MODIFIERS[self._profile.operating_system]
        session.defer(lambda: session.actions.press_keys(modifier, OWN_SIZE_KEY))

        for _ in range(MOST_ENLARGEMENTS):
            session.actions.press_keys(modifier, ENLARGE_KEY)
            width = self._page_width()

            if width <= WIDTH:
                return width

        raise StepFailure(MAKE_NARROW, f"a page at most {WIDTH} pixels wide",
            f"{width} pixels in a window {session.read_window().bounds.width} wide")

    # How many CSS pixels the page says its window is wide.
    def _page_width(self) -> int:
        state = self._browser.target.describe_page().text
        found = PAGE_WIDTH.search(state)

        if found is None:
            raise StepFailure(MAKE_NARROW, "a page that tells the width of its window", state)

        return int(found[1])

    # Drops the file on its box out of a window beside that of the browser, which it would cover. That window gets no
    # more room than it needs, because the screen of a Mac ends soon after it.
    def _drop_beside(self, session: Session, file: Path) -> None:
        window = session.read_window().bounds
        area = replace(window, left=right(window), width=SIZE + 2 * INSET)
        drop_file(session, self._supplies.foreign_drag, file, area)


# Requires that no control and no text of the page reaches over a side of the page or of the window.
def _require_sides(session: Session, step: str) -> None:
    session.waits.wait_until(step, "nothing beyond the sides of the page", lambda: list(_beyond_sides(session)),
        lambda found: not found, STEP_SECONDS)


# Each control and text of the page that reaches over a side, in words. One without an area does not show.
def _beyond_sides(session: Session) -> Iterator[str]:
    page = session.read_controls()
    shown = intersection(page.bounds, session.read_window().bounds)

    for control in page.walk():
        area = control.bounds
        has_area = area.width > 0 and area.height > 0

        if has_area and (area.left < shown.left - ROUNDING or right(area) > right(shown) + ROUNDING):
            yield (f"{control.role.value} {control.name!r} from {area.left} to {right(area)} in a page from "
                f"{shown.left} to {right(shown)}")
