# Live tests of the keys that enlarge and shrink the page of the published desktop app, and of its tab strip then.
# live_desktop.py runs them.
import sys

from cases.geometry import right
from cases.locators import Locators
from desktop.limits import WAIT_SECONDS
from desktop.window_steps import place, wait_for_place
from desktop.window_test_case import DRAG, MANY_TABS, ROUNDING, WindowTestCase
from driver.session import Session
from driver.systems import WINDOWS

# The keys that change the size of the page with the modifier of the system, each with how often a test presses it and
# the scale of the page then. The page follows each press but the last one of the keys that enlarge and shrink it.
SCALE_KEYS = (("=", 6, 2.0), ("-", 11, 0.5), ("0", 1, 1.0))

# The size of the window for a scaled page, in whose first row a tab still fits at the largest scale, on a system that
# needs room for the drags.
SCALED_SIZE = (900, 460)


# The page at another scale than its own.
class PageScaleTests(WindowTestCase):
    # The width of the plus.
    def plus_width(self, session: Session) -> float:
        return Locators(session.read_controls()).strip().plus.bounds.width

    # Presses the key with the modifier of the system as often as told, and waits until the page has the scale, at which
    # the plus, whose width in a page that is not scaled is given, is as much wider.
    def scale_page(self, session: Session, key: str, presses: int, scale: float, width: float) -> None:
        for _ in range(presses):
            session.actions.press_keys(self.system.traits.modifier, key)

        self.scale = scale
        session.waits.wait_until(f"press {key!r} {presses} times", f"a plus {width * scale} wide",
            lambda: self.plus_width(session), lambda found: abs(found - width * scale) <= ROUNDING, WAIT_SECONDS)

    # Checks that the strip of a scaled page still works: no tab lies under a window button, the plus adds a tab, the
    # move area moves the window there and back, and the window is maximized and restored.
    def check_scaled_strip(self, session: Session) -> None:
        self.wait_for_layout(session, ROUNDING)
        strip = Locators(session.read_controls())
        self.assertEqual([], strip.window_button_overlaps())
        tabs = self.tab_count(session)
        session.actions.click(strip.strip().plus.bounds.center)
        self.wait_for_tab_count(session, "click the plus", tabs + 1)

        for distance in (DRAG, -DRAG):
            self.check_window_drag(session, distance, distance, ROUNDING, self.system.traits.move_error)

        if sys.platform == WINDOWS:
            from desktop.maximize_place import wait_for_maximize_place
            wait_for_maximize_place(session, "scale the page", ROUNDING)

        before = place(session.read_window())
        self.maximize(session, ROUNDING)
        self.frame.toggle_maximized(session, self.scale)
        wait_for_place(session, "restore the window", before)

    # How far the language button and the settings button keep from the ends of the place that the window buttons and
    # the move area leave them.
    def strip_end_room(self, session: Session) -> tuple[float, float]:
        start, end = self.frame.row_ends(session, self.scale)
        language, settings = (button.bounds for button in self.strip_end(session, self.scale))
        return language.left - start, end - right(settings)

    # The keys that enlarge and shrink a page in a browser do so between half and double the size, and the strip works
    # at both ends, with more tabs than fit side by side.
    def test_the_keys_enlarge_and_shrink_the_page(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.make_room(session, SCALED_SIZE)
            width = self.plus_width(session)
            self.add_tabs(session, MANY_TABS)

            for key, presses, scale in SCALE_KEYS:
                self.scale_page(session, key, presses, scale, width)
                self.check_scaled_strip(session)

    # A drag of the right edge narrows the window to its least width and no further. The first row of a page of the
    # largest scale then still holds the language button, the settings button, the move area and the window buttons side
    # by side.
    def test_the_first_row_of_the_largest_page_fits_the_least_window(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.make_room(session, SCALED_SIZE)
            key, presses, scale = SCALE_KEYS[0]
            self.scale_page(session, key, presses, scale, self.plus_width(session))
            self.check_least_size(session, (1, 0))
            session.waits.wait_until("narrow the window", "the end of the strip beside the window buttons",
                lambda: self.strip_end_room(session), lambda room: min(room) >= -ROUNDING, WAIT_SECONDS)
            self.assertEqual([], Locators(session.read_controls()).window_button_overlaps())
