# Contract tests of SystemDrag, the drag from a window of another program, on a stand-in for that window.
import unittest
from unittest import mock

from cases.drag_kind import DragKind
from driver.point import Point
from driver.rectangle import Rectangle
from driver.step_failure import StepFailure
from fakes.fake_target import FakeTarget
from system_drag import SystemDrag

# The area of an app window that has room for the window of the drag at either side, and of one that is so narrow that
# both places of that window hold the middle.
WIDE = Rectangle(100, 100, 1000, 640)
NARROW = Rectangle(100, 100, 800, 640)

# Where the window of the drag starts over the left and over the right corner of WIDE, and a place that each covers.
LEFT_CORNER = Point(120, 320)
RIGHT_CORNER = Point(680, 320)
AT_THE_LEFT = Point(300, 500)
AT_THE_RIGHT = Point(900, 500)

# A place that the window of the drag covers over either corner of NARROW.
MIDDLE = Point(500, 680)

VALUE = "pal"


# SystemDrag on fakes.
class SystemDragTests(unittest.TestCase):
    # Puts the stand-in in the place of the window.
    def setUp(self) -> None:
        self.fake = FakeTarget()
        self.drag = SystemDrag(self.fake.input_device, self.fake.window_reader, self.fake.clock)
        patch = mock.patch("system_drag.DragSource")
        self.source = patch.start()
        self.addCleanup(patch.stop)

    # Drops VALUE at the end in the app window, as SystemDrag.drop does, from a window whose drag ends there.
    def drop(self, app_window: Rectangle, end: Point, jump_from: Point | None = None) -> None:
        source = self.source.return_value.__enter__.return_value
        source.start = Point(0, 0)
        source.drag_end.return_value = end
        self.drag.drop(DragKind.TEXT, VALUE, app_window, end, jump_from)

    # The window of the drag shows over the corner where it covers no place of the drag.
    def test_the_window_of_the_drag_covers_no_place_of_the_drag(self) -> None:
        for end, corner in ((AT_THE_LEFT, RIGHT_CORNER), (AT_THE_RIGHT, LEFT_CORNER)):
            with self.subTest(end=end):
                self.drop(WIDE, end)
                self.source.assert_called_with(DragKind.TEXT, VALUE, corner, end)

    # A fault: the window of the drag covers a place of the drag over either corner, in a narrow app window or because
    # the pointer jumps from one side to the other. The step fails with the places before that window shows.
    def test_a_window_of_the_drag_over_a_place_of_the_drag_fails_the_step(self) -> None:
        for app_window, end, jump_from, at_the_left in ((NARROW, MIDDLE, None, MIDDLE),
            (WIDE, AT_THE_RIGHT, AT_THE_LEFT, AT_THE_LEFT)):
            with self.subTest(app_window=app_window), self.assertRaises(StepFailure) as raised:
                self.drop(app_window, end, jump_from)

            self.assertEqual(f"drag {VALUE!r} to {end}: expected a window of the drag that covers no place of the "
                f"drag; last observed one that covers {[at_the_left]} at the lower left corner of {app_window} and "
                f"{[end]} at the right one", str(raised.exception))

        self.source.assert_not_called()

    # A fault: another window lies over the app and takes the drop. The step fails, although the drag ended there.
    def test_a_drop_on_another_window_fails_the_step(self) -> None:
        self.fake.window_reader.covered = True

        with self.assertRaisesRegex(StepFailure, "expected the app window and no other one at the place of the drop"):
            self.drop(WIDE, AT_THE_LEFT)
