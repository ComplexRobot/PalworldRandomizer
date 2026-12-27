# Tests that the way from control to control brings one press for each move of the keyboard focus.
import unittest
from dataclasses import replace
from unittest import mock

from case_fakes.profiles import WINDOWS_DESKTOP
from case_fakes.simulated_target import SimulatedTarget
from cases.warning_cases import WARNING_CASE_NAME
from driver.control import Control
from driver.key import Key


# The control and those that it holds, a pixel further up, as after the page scrolled.
def scrolled(control: Control) -> Control:
    return replace(control, bounds=replace(control.bounds, top=control.bounds.top - 1),
        children=tuple(scrolled(child) for child in control.children))


# The way to the date format on Setup of the simulated app.
class FocusStepsTests(unittest.TestCase):
    # The first read after each press still finds the keys on the control before, which has moved. The date format is
    # the second text box, so two presses reach it.
    def test_a_control_that_moves_with_the_keys_brings_no_press(self) -> None:
        simulated = SimulatedTarget(WINDOWS_DESKTOP)
        read, press = simulated.app.read_controls, simulated.app.press_key
        late: list[Control] = []
        presses: list[Key | str] = []

        # Presses the key, and keeps the controls from before a press of the Tab key for the next read.
        def press_key(key: Key | str) -> None:
            if key == Key.TAB:
                late.append(scrolled(read()))
                presses.append(key)

            press(key)

        # The controls from before the last press of the Tab key at the first read after it, else those of now.
        def read_controls() -> Control:
            return late.pop() if late else read()

        with mock.patch.multiple(simulated.app, press_key=press_key, read_controls=read_controls):
            simulated.run_case(WARNING_CASE_NAME)

        self.assertEqual([Key.TAB, Key.TAB], presses)
