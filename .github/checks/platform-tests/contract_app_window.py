# Contract tests of what the macOS driver says about the focus of the app window. They run the driver's own code on
# every system, on stand-ins for the accessibility calls and for the command that lists the running apps.
import subprocess
import unittest
from contextlib import nullcontext
from unittest import mock

from macos.accessibility_attributes import FOCUSED_WINDOW, FRONTMOST
from macos.app_window import AppWindow

WINDOW = 1
OTHER_WINDOW = 2
FRONT_APP = "ASN:0x0-0xd00d:"
ANSWERS = {
    ("front",): f"{FRONT_APP}\n",
    ("info", "-only", "name,pid", FRONT_APP): '"LSDisplayName"="Finder"\n"pid"=336\n',
}


# Stands in for a run of lsappinfo while the Finder is in front.
def run_lsappinfo(command: list[str], **options: object) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(command, 0, ANSWERS[tuple(command[1:])])


# The focus of the app window.
class AppWindowTests(unittest.TestCase):
    # What the driver reads of the window's focus while the app reports the two values.
    def read_focus(self, frontmost: bool, focused: int) -> tuple[bool, str]:
        accessibility = mock.Mock()
        accessibility.application.return_value = nullcontext(0)
        accessibility.attributes.return_value = nullcontext({FRONTMOST: frontmost, FOCUSED_WINDOW: focused})
        core = mock.Mock(equal=lambda first, second: first == second)

        with mock.patch("subprocess.run", run_lsappinfo):
            return AppWindow(accessibility, core, mock.Mock(), mock.Mock()).read_focus(WINDOW)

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


if __name__ == "__main__":
    unittest.main()
