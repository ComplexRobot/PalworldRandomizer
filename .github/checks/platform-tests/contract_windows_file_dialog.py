# Contract tests of how the Windows driver finds a dialog of Windows, puts its windows into words and enters a path in
# it. They run on Windows, on stand-ins for the calls of the system.
import sys
import unittest
from functools import partial
from unittest import mock

from driver.control import Control
from driver.driver_error import DriverError
from driver.key import Key
from driver.role import Role
from driver.step_failure import StepFailure
from driver.systems import WINDOWS
from fakes.controls import content
from fakes.dialog_input import BOX_AREA, COPY_COMMAND, ENTER, FILE, PASTE
from fakes.fake_control_reader import FakeControlReader
from fakes.fake_target import FakeTarget

# The handles of the browser's window and another one, of a dialog of each, and of a hidden dialog and a pop-up of the
# browser's window.
BROWSER_WINDOW, OTHER_WINDOW, DIALOG, OTHER_DIALOG, HIDDEN_DIALOG, POP_UP = range(1, 7)

# The id of the process of each window, less the handle of the window.
PROCESSES = 100


# How the driver finds a dialog of Windows and its box, on stand-ins for the calls of the system.
@unittest.skipUnless(sys.platform == WINDOWS, "the module of the calls loads the libraries of Windows")
class WindowsFileDialogTests(unittest.TestCase):
    # Builds the dialog of BROWSER_WINDOW on fakes, among windows of which none is that dialog.
    def setUp(self) -> None:
        from windows import win32
        from windows.dialog_window import DialogWindow
        from windows.path_box import PathBox
        from windows.windows_file_dialog import WindowsFileDialog, name_box
        from windows.windows_messages import DIALOG_CLASS

        owners = {DIALOG: BROWSER_WINDOW, OTHER_DIALOG: OTHER_WINDOW, HIDDEN_DIALOG: BROWSER_WINDOW,
            POP_UP: BROWSER_WINDOW}
        self.windows = [BROWSER_WINDOW, OTHER_WINDOW, OTHER_DIALOG, HIDDEN_DIALOG, POP_UP]
        self.enterContext(mock.patch.multiple(win32, top_level_windows=lambda: self.windows,
            owner_of=lambda handle: owners.get(handle, 0), is_visible=lambda handle: handle != HIDDEN_DIALOG,
            window_class=lambda handle: "Other" if handle == POP_UP else DIALOG_CLASS,
            window_title=lambda handle: f"Window {handle}", window_process_id=lambda handle: PROCESSES + handle,
            program_name=lambda process_id: f"{process_id}.exe", key_window=lambda: self.key_window))
        self.key_window = OTHER_WINDOW
        self.run_command = self.enterContext(mock.patch("windows.path_box.run_command"))
        self.fake = FakeTarget()
        self.reader = FakeControlReader([])
        window = DialogWindow(lambda handle: win32.owner_of(handle) == BROWSER_WINDOW)
        self.dialog = WindowsFileDialog(window, self.reader, PathBox(partial(name_box, window, self.reader),
            self.fake.clock), self.fake.input_device, Key.DOWN)

    # Opens the dialog, whose box has the keys and holds the text. Windows gives the box a holder with that state.
    def open(self, text: str) -> None:
        box = Control(Role.COMBO_BOX, "File name:", BOX_AREA)
        holder = Control(Role.OTHER, text, BOX_AREA, focused=True, children=(box,))
        types = Control(Role.COMBO_BOX, "Files of type:", BOX_AREA)
        self.windows.append(DIALOG)
        self.reader.root = content(holder, types)

    # The dialog is the one that the window owns, whatever process opened it, and no other window.
    def test_the_dialog_is_the_one_that_the_window_owns(self) -> None:
        self.assertFalse(self.dialog.is_open())
        self.open("")
        self.assertTrue(self.dialog.is_open())

    # The words for a dialog that is missing name every window that can be the dialog, also one that does not show.
    def test_the_words_for_the_windows_hold_a_hidden_dialog(self) -> None:
        self.assertEqual("the windows of the app: #32770 'Window 5' (hidden, owned), Other 'Window 6' (visible, owned)",
            self.dialog.describe_windows())

    # The words for the window with the keys name it with its program, whatever program that is.
    def test_the_words_for_the_keys_name_the_window_and_its_program(self) -> None:
        self.assertEqual("the window with the keys: #32770 'Window 2' (visible, not owned) of 102.exe",
            self.dialog.describe_key_window())
        self.key_window = 0
        self.assertEqual("the window with the keys: none", self.dialog.describe_key_window())

    # A window can close while the driver puts it into words, which then hold the error in place of failing the wait.
    def test_the_words_hold_the_error_of_a_window_that_closed(self) -> None:
        from windows import win32

        closed = mock.Mock(side_effect=DriverError("it closed"))

        with mock.patch.multiple(win32, window_title=closed, program_name=closed):
            self.assertEqual("the window with the keys: #32770 without a readable title (it closed) "
                "(visible, not owned) of an unknown program (it closed)", self.dialog.describe_key_window())

    # The path goes to the box over the clipboard, and Enter follows once the box holds it.
    def test_the_dialog_takes_a_whole_path(self) -> None:
        self.open(str(FILE))

        self.dialog.choose(FILE)

        self.assertIn(COPY_COMMAND, self.run_command.call_args.args[0])
        self.assertEqual([*PASTE, *ENTER], self.fake.inputs())

    # A fault: the box holds only the start of the path. The step fails with that text and does not press Enter.
    def test_the_dialog_does_not_take_a_part_of_a_path(self) -> None:
        self.open("Pal")

        with self.assertRaisesRegex(StepFailure, f"^enter {FILE} in the file dialog: .*last observed .*name='Pal'"):
            self.dialog.choose(FILE)

        self.assertEqual(PASTE, self.fake.inputs())
