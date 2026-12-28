# Contract tests of what the macOS driver says about the focus of the app window, about the element at a point and about
# the app that takes the pointer there. They run the driver's own code on every system, on stand-ins for the
# accessibility calls and for the command that lists the running apps.
import subprocess
import unittest
from contextlib import nullcontext
from unittest import mock

from driver.point import Point
from driver.synchronizer import wait_until
from fakes.fake_clock import FakeClock
from macos.accessibility import INVALID_ELEMENT, NOT_IMPLEMENTED, SUCCESS, Accessibility
from macos.accessibility_attributes import FOCUSED_WINDOW, FRONTMOST
from macos.app_window import AppWindow
from macos.mac_window_reader import MacWindowReader

WINDOW = 1
OTHER_WINDOW = 2
APP = 7
OTHER_APP = 8
FRONT_APP = "ASN:0x0-0xd00d:"
ANSWERS = {
    ("front",): f"{FRONT_APP}\n",
    ("info", "-only", "name,pid", FRONT_APP): '"LSDisplayName"="Finder"\n"pid"=336\n',
}


# Stands in for a run of lsappinfo while the Finder is in front.
def run_lsappinfo(command: list[str], **options: object) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(command, 0, ANSWERS[tuple(command[1:])])


# The focus of the app window and the element at a point.
class AppWindowTests(unittest.TestCase):
    # What the driver reads of the window's focus while the app reports the two values.
    def read_focus(self, frontmost: bool, focused: int) -> tuple[bool, str]:
        accessibility = mock.Mock()
        accessibility.application.return_value = nullcontext(0)
        accessibility.attributes.return_value = nullcontext({FRONTMOST: frontmost, FOCUSED_WINDOW: focused})
        core = mock.Mock(equal=lambda first, second: first == second)

        with mock.patch("subprocess.run", run_lsappinfo):
            return AppWindow(accessibility, core, mock.Mock()).read_focus(WINDOW)

    # The focused window of the app in front has the keys.
    def test_the_focused_window_of_the_front_app_has_the_keys(self) -> None:
        self.assertEqual((True, "the app is the frontmost app, and the window is its focused window"),
            self.read_focus(True, WINDOW))

    # While another app is in front, the reason names that app.
    def test_the_reason_names_the_app_in_front(self) -> None:
        self.assertEqual((False, 'the app is not the frontmost app, which is "LSDisplayName"="Finder" "pid"=336, and '
            "the window is its focused window"), self.read_focus(False, WINDOW))

    # While another window of the app has the keys, the reason says so.
    def test_the_reason_tells_of_another_focused_window(self) -> None:
        self.assertEqual((False, "the app is the frontmost app, and the window is not its focused window"),
            self.read_focus(True, OTHER_WINDOW))

    # The system fails the first question for the element at a point. A wait asks again, and takes the answer for an
    # element that has gone since.
    def test_a_wait_bears_one_failed_question_for_the_element_at_a_point(self) -> None:
        clock = FakeClock()

        with mock.patch("ctypes.CDLL") as load:
            window = AppWindow(Accessibility(mock.Mock(), clock), mock.Mock(), mock.Mock())

        load.return_value.AXUIElementCopyElementAtPosition.side_effect = [NOT_IMPLEMENTED, SUCCESS]
        load.return_value.AXUIElementCopyMultipleAttributeValues.return_value = INVALID_ELEMENT
        wait_until(clock, "look at the point", "no subrole", lambda: window.subrole_at(Point(10, 20)),
            lambda subrole: subrole is None, 1)

    # The app takes the pointer at a point where the element is its own, and not where it is that of another app.
    def test_the_app_takes_the_pointer_where_no_other_app_covers_it(self) -> None:
        accessibility = mock.Mock()
        reader = MacWindowReader(accessibility, mock.Mock(), mock.Mock(), mock.Mock(process_id=APP))

        for owner in (APP, OTHER_APP):
            with self.subTest(owner=owner):
                accessibility.element_at.return_value = nullcontext(WINDOW)
                accessibility.process_id.return_value = owner
                self.assertEqual(owner == APP, reader.takes_pointer_at(Point(10, 20)))
