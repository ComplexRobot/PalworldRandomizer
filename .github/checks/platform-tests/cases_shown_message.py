# Tests that the message of a warning counts as whole wherever it lies in the window. cases_planted_faults.py holds the
# messages that do not show whole.
import unittest

from case_fakes.profiles import CHROME_ON_WINDOWS
from case_fakes.simulated_target import SimulatedTarget
from cases.case_context import CaseContext
from cases.geometry import bottom
from cases.locators import Locators
from cases.new_tab_page import SETTINGS_PAGE
from cases.shown_message import read_message
from cases.warning_cases import REST, resting_on_a_warning_shows_its_message
from driver.point import Point
from driver.session import Session


# The message of the warning on the simulated app.
class ShownMessageTests(unittest.TestCase):
    # The message reaches over the end of the Settings page, but not over that of the window, and counts as whole.
    def test_a_message_over_the_end_of_the_page_is_whole(self) -> None:
        simulated = SimulatedTarget(CHROME_ON_WINDOWS)

        with Session("a message", simulated.target, simulated.clock, simulated.output) as session:
            context = CaseContext(session, simulated.profile, simulated.supplies)
            resting_on_a_warning_shows_its_message(context)
            locators = Locators(session.read_controls())
            window = locators.window_area()
            after = context.picture(REST, window)
            session.actions.move(Point(window.left, window.top))
            message = read_message(REST, context.picture(REST, window), after)

        self.assertGreater(bottom(message), bottom(locators.page_area(SETTINGS_PAGE)))
        self.assertLess(bottom(message), bottom(window))
