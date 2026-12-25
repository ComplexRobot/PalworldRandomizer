# Contract tests of how the macOS driver launches Safari and closes its windows, on a stand-in for the accessibility
# calls, without a real Safari and without psutil, which the job of these tests lacks.
import sys
import unittest
from collections.abc import Iterator
from contextlib import contextmanager, nullcontext
from pathlib import Path
from types import ModuleType
from unittest import mock

from driver.driver_error import DriverError
from driver.step_failure import StepFailure
from fakes.fake_clock import FakeClock
from macos.accessibility import Accessibility
from macos.accessibility_attributes import WINDOWS

with mock.patch.dict(sys.modules, {"psutil": mock.Mock(Process=object)}):
    from macos import safari_processes

ADDRESS = "http://127.0.0.1:1/"
APPLICATION = 1
WINDOW = 2
BUTTON = 3


# The launch of Safari and the end of a start.
class SafariProcessesTests(unittest.TestCase):
    # Builds the processes of a Safari that opens a window at its launch and closes it on a press of its button.
    def setUp(self) -> None:
        self.windows: list[int] = []
        self.launches = 0
        self.stays_open = 0
        self.accessibility = mock.Mock(spec=Accessibility)
        self.accessibility.application.side_effect = lambda process_id: nullcontext(APPLICATION)
        self.accessibility.attributes.side_effect = self.attributes
        self.accessibility.press.side_effect = self.press
        self.processes = self.new_processes()
        self.commands = self.replace(safari_processes, "run_command", side_effect=self.run_command)
        self.end_safari = self.replace(safari_processes, "end_safari")
        self.safari = mock.Mock(pid=5)
        self.replace(safari_processes, "_safari", return_value=self.safari)

    # The processes of a Safari that no start launched yet.
    def new_processes(self) -> safari_processes.SafariProcesses:
        return safari_processes.SafariProcesses(Path("Safari.app"), (), self.accessibility, FakeClock())

    # Puts a stand-in for the name in the module in place until the test ends.
    def replace(self, module: ModuleType, name: str, **settings: object) -> mock.Mock:
        patch = mock.patch.object(module, name, **settings)
        self.addCleanup(patch.stop)
        return patch.start()

    # Runs the command open, which opens a window.
    def run_command(self, command: list[str | Path], _: float) -> str:
        self.launches += "--args" in command
        self.windows = [WINDOW]
        return ""

    # The windows of the application, or the close button of a window.
    @contextmanager
    def attributes(self, element: int, _: tuple[str, ...]) -> Iterator[dict[str, object]]:
        yield {WINDOWS: list(self.windows)} if element == APPLICATION else {safari_processes.CLOSE_BUTTON: BUTTON}

    # Closes the window, unless it belongs to one of the first launches that stay open.
    def press(self, _: int) -> None:
        if self.launches > self.stays_open:
            self.windows = []

    # The first start launches Safari, and the later ones only open their addresses in it.
    def test_only_the_first_start_launches_safari(self) -> None:
        for _ in range(2):
            self.processes.start(ADDRESS)
            self.assertEqual(ADDRESS, self.commands.call_args.args[0][-1])
            self.processes.stop()
            self.assertEqual([], self.windows)

        self.assertEqual(1, self.launches)
        self.end_safari.assert_called_once()

    # A window that refuses its size stops no start.
    def test_a_window_that_refuses_its_size_stops_no_start(self) -> None:
        self.accessibility.set_numbers.side_effect = DriverError("refused")

        self.processes.start(ADDRESS)

        self.assertEqual(1, self.launches)

    # A fault: the command open opens the window and hangs. The start goes on.
    def test_a_command_that_hangs_after_the_window_opened_stops_no_start(self) -> None:
        # Opens the window and fails as a command that hangs does.
        def hang(command: list[str | Path], limit_seconds: float) -> str:
            self.run_command(command, limit_seconds)
            raise DriverError("the command open still ran after 60 seconds")

        self.commands.side_effect = hang

        self.processes.start(ADDRESS)

        self.assertEqual(1, self.launches)

    # A Safari that never started or that ended does not run, which the reader of its window says.
    def test_a_safari_that_ended_does_not_run(self) -> None:
        with self.assertRaisesRegex(DriverError, "Safari does not run"):
            self.processes.require_running()

        self.processes.start(ADDRESS)
        self.processes.require_running()
        self.safari.is_running.return_value = False

        with self.assertRaisesRegex(DriverError, "Safari does not run"):
            self.processes.require_running()

    # A launch whose window stays open is repeated once, and the start fails when that window stays too.
    def test_a_launch_whose_window_stays_open_is_repeated_once(self) -> None:
        self.stays_open = 1
        self.processes.start(ADDRESS)
        self.assertEqual(2, self.launches)

        self.stays_open = 4

        with self.assertRaisesRegex(StepFailure, "close the windows of Safari"):
            self.new_processes().start(ADDRESS)

        self.assertEqual(4, self.launches)

    # A window that stays open at the end of a start ends Safari, so that the next start launches it anew.
    def test_a_window_that_stays_open_ends_safari(self) -> None:
        self.processes.start(ADDRESS)
        self.end_safari.reset_mock()
        self.stays_open = 1

        self.processes.stop()

        self.end_safari.assert_called_once()



# The end of a Safari that runs.
class SafariEndTests(unittest.TestCase):
    # A Safari that ends passes. A fault: it still runs after the limit. The end fails as a driver does.
    def test_a_safari_that_does_not_end_fails_as_a_driver_does(self) -> None:
        process = mock.Mock()

        with (mock.patch.object(safari_processes, "_safari", return_value=process),
            mock.patch.object(safari_processes, "end_processes", return_value=[]) as end):
            safari_processes.end_safari()
            end.return_value = [process]

            with self.assertRaisesRegex(DriverError, "Safari still ran"):
                safari_processes.end_safari()
