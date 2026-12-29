# Contract tests of InputActions, the input a case sends through a driver's InputDevice.
import unittest
from unittest import mock

from driver.driver_error import DriverError
from driver.input_actions import InputActions
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point
from driver.step_failure import StepFailure
from fakes.fake_target import FakeTarget


# InputActions on fakes.
class InputActionsTests(unittest.TestCase):
    # Builds the actions on a fresh fake target.
    def setUp(self) -> None:
        self.fake = FakeTarget()
        self.actions = InputActions(self.fake.input_device, self.fake.window_reader, self.fake.clock)

    # A double-click moves the pointer first and then clicks twice in a row.
    def test_a_double_click_moves_the_pointer_then_clicks_twice_in_a_row(self) -> None:
        self.actions.click(Point(10, 20), count=2)

        self.assertEqual(["move 10,20", "click left 2"], self.fake.events)

    # A middle click clicks the middle button once.
    def test_a_middle_click_clicks_the_middle_button_once(self) -> None:
        self.actions.click(Point(10, 20), MouseButton.MIDDLE)

        self.assertEqual(["move 10,20", "click middle 1"], self.fake.events)

    # The last press is the one that the evidence tells, with the seconds since then and what the device found at its
    # place before the button went down.
    def test_the_last_press_tells_its_place_and_its_age(self) -> None:
        self.assertEqual("None.", self.actions.describe_last_press())
        self.actions.click(Point(10, 20))
        self.fake.clock.sleep(2)

        with mock.patch.object(self.fake.input_device, "describe_place", return_value="a window"):
            self.actions.press(Point(30.5, 40), MouseButton.RIGHT)

        self.fake.clock.sleep(3)
        self.actions.release(MouseButton.RIGHT)
        self.assertEqual("3.0 seconds ago, right at 30.5,40 on a window", self.actions.describe_last_press())

    # The wheel turns once the pointer is at the point.
    def test_the_wheel_turns_at_the_point(self) -> None:
        self.actions.turn_wheel(Point(10, 20), 3)

        self.assertEqual(["move 10,20", "turn wheel 3"], self.fake.events)

    # Keys go down in order and come up in reverse order, after a check of the foreground.
    def test_keys_are_pressed_in_order_and_released_in_reverse(self) -> None:
        self.actions.press_keys(Key.SHIFT, Key.COMMAND, "]")

        self.assertEqual(["read window", "press Shift", "press Command", "press ]", "release ]", "release Command",
            "release Shift"], self.fake.events)

    # Keys in turn come up before the next one goes down, and the foreground is checked once before the first.
    def test_keys_in_turn_follow_one_check_of_the_foreground(self) -> None:
        self.actions.press_in_turn(Key.ENTER, "a")

        self.assertEqual(["read window", "press Enter", "release Enter", "press a", "release a"], self.fake.events)

    # A fault: another window is in the foreground. None of the keys in turn is sent.
    def test_no_key_in_turn_is_sent_while_another_window_is_in_the_foreground(self) -> None:
        self.fake.window_reader.set_foreground(False)

        with self.assertRaisesRegex(StepFailure, "press Enter, a: expected the app window in the foreground"):
            self.actions.press_in_turn(Key.ENTER, "a")

        self.assertEqual(["read window"], self.fake.events)

    # Control goes down before the pointer moves and comes up after the click, after a check of the foreground.
    def test_control_is_held_around_a_control_click(self) -> None:
        self.actions.control_click(Point(10, 20))

        self.assertEqual(["read window", "press Control", "move 10,20", "click left 1", "release Control"],
            self.fake.events)

    # A fault: the system takes no press of the third key. The two keys pressed before it come up again.
    def test_the_keys_pressed_before_a_failing_press_are_released(self) -> None:
        self.fake.input_device.failing_key = "]"

        with self.assertRaises(DriverError):
            self.actions.press_keys(Key.SHIFT, Key.COMMAND, "]")

        self.assertEqual(["read window", "press Shift", "press Command", "release Command", "release Shift"],
            self.fake.events)

    # A fault: another window is in the foreground. No key is sent and the step names the window's state.
    def test_no_key_is_sent_while_another_window_is_in_the_foreground(self) -> None:
        self.fake.window_reader.set_foreground(False)

        with self.assertRaises(StepFailure) as raised:
            self.actions.press_keys(Key.CONTROL, "t")

        self.assertIn("press Control+t: expected the app window in the foreground; last observed WindowState(",
            str(raised.exception))
        self.assertEqual(["read window"], self.fake.events)

    # A fault: another window is in the foreground. No text is typed.
    def test_no_text_is_typed_while_another_window_is_in_the_foreground(self) -> None:
        self.fake.window_reader.set_foreground(False)

        with self.assertRaises(StepFailure):
            self.actions.type_text("pal")

        self.assertEqual(["read window"], self.fake.events)

    # Text goes to the app window in the foreground.
    def test_text_is_typed_into_the_app_window_in_the_foreground(self) -> None:
        self.actions.type_text("pal")

        self.assertEqual(["read window", "type pal"], self.fake.events)

    # A key given as more than one character is refused before anything is sent.
    def test_a_key_given_as_text_of_two_characters_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            self.actions.press_keys(Key.CONTROL, "Tab")

        self.assertEqual([], self.fake.events)

    # A drag that a case left with the button down is released by release_held, and only once.
    def test_release_held_lets_go_of_the_button_a_drag_left_down_once(self) -> None:
        self.actions.press(Point(1, 2))
        self.actions.move(Point(3, 4))
        self.actions.release_held()
        self.actions.release_held()

        self.assertEqual(["move 1,2", "press left", "move 3,4", "release left"], self.fake.events)

    # A button the case released is not released again.
    def test_a_button_the_case_released_is_not_released_again(self) -> None:
        self.actions.press(Point(1, 2))
        self.actions.release()
        self.actions.release_held()

        self.assertEqual(["move 1,2", "press left", "release left"], self.fake.events)

    # A fault: the release of a key fails. The other keys come up, and the key still down is released by release_held.
    def test_keys_left_down_by_a_failing_release_are_released_by_release_held(self) -> None:
        self.fake.input_device.failing_release = "t"

        with self.assertRaises(DriverError):
            self.actions.press_keys(Key.CONTROL, "t")

        self.actions.release_held()

        self.assertEqual(["read window", "press Control", "press t", "release Control", "release t"],
            self.fake.events)

    # A fault: the release of a key fails again in release_held. The button held before it still comes up.
    def test_release_held_goes_on_after_a_failing_release(self) -> None:
        self.actions.press(Point(1, 2))

        for step in (lambda: self.actions.press_keys("t"), self.actions.release_held):
            self.fake.input_device.failing_release = "t"

            with self.assertRaises(DriverError):
                step()

        self.assertEqual("release left", self.fake.events[-1])
