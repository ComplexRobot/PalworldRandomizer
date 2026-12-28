# Tests that the choice in a dropdown bears an app that lists no control for a moment while a list opens or closes.
# cases_planted_faults.py holds the lists that stay shut or open.
import unittest
from dataclasses import replace
from unittest import mock

from case_fakes.profiles import WINDOWS_DESKTOP
from case_fakes.simulated_target import SimulatedTarget
from cases.language_cases import LANGUAGE_DROPDOWN_CASE_NAME
from driver.control import Control


# The choice in the dropdown of the language on the simulated app.
class DropdownTests(unittest.TestCase):
    # The first read after the list opened and the first one after it closed find no control. Neither fails the case.
    def test_one_read_without_controls_at_each_change_of_the_list_is_no_failure(self) -> None:
        simulated = SimulatedTarget(WINDOWS_DESKTOP)
        read = simulated.app.read_controls
        seen = [False]

        # The controls, or the window alone at the first read after a change of a list.
        def read_controls() -> Control:
            root = read()
            is_open = any(control.expanded for control in root.walk())

            if is_open == seen[-1]:
                return root

            seen.append(is_open)
            return replace(root, children=())

        with mock.patch.object(simulated.app, "read_controls", read_controls):
            simulated.run_case(LANGUAGE_DROPDOWN_CASE_NAME)

        self.assertEqual([False, True, False], seen)
