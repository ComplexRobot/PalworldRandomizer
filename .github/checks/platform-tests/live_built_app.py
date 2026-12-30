# Live tests of the desktop app as Visual Studio starts it: the .NET program that DESKTOP_APP names, in the folder of a
# build, which opens the window and does its work for the page of that window. They run on Windows and need psutil from
# PyPI.
import unittest

import psutil

from desktop.app_processes import dotnet_programs, page_processes
from desktop.kept_files import keep_game_files
from desktop.limits import START_SECONDS, WAIT_SECONDS
from desktop.live_run import run_live_tests
from driver.clock import Clock
from driver.desktop_executable import desktop_executable
from driver.error_log import marked_error_log
from driver.launched_process import LaunchedProcess
from driver.phases import APP_ANSWERED, UI_SHOWN
from driver.processes import end_processes
from driver.synchronizer import wait_until
from windows import win32
from windows.shown_windows import shown_windows

HOST = "PalworldRandomizer.exe"

# The class of the window in which Tao, the window library of the desktop host, takes the messages of its threads. The
# system counts it as visible, but it is transparent and off the taskbar.
MESSAGE_WINDOW_CLASS = "Tao Thread Event Target"

# The seconds after which the run counts as stuck.
RUN_SECONDS = 300


# The app that starts with its .NET program.
class BuiltAppTests(unittest.TestCase):
    # Starts the program with two game files that the user chose before, and waits until the page of its window shows
    # and got the answer of the program. The page then runs in a process of its own and started one copy of the
    # program, and the error log has no new entry.
    def setUp(self) -> None:
        keep_game_files()
        self.clock = Clock()
        self.log = marked_error_log()
        self.started: list[psutil.Process] = []
        self.program = LaunchedProcess(desktop_executable())
        self.program.start()
        self.addCleanup(self.stop_all)
        self.wait_for_line(UI_SHOWN)
        self.wait_for_line(APP_ANSWERED)
        self.host, = psutil.Process(self.program.process_id).children()
        self.assertEqual(HOST, self.host.name())
        self.assertNotEqual([], page_processes(self.host))
        self.assertEqual(1, len(dotnet_programs(self.host)))
        self.assertEqual((), self.log.new_entries())
        self.started = [self.host, *self.host.children(recursive=True)]

    # Ends what still runs of the app.
    def stop_all(self) -> None:
        print(f"Output of the app:\n{self.program.output()}", flush=True)
        self.program.stop()
        end_processes(self.running(), WAIT_SECONDS)

    # Waits until the window wrote the line that starts with the text to the output of the program.
    def wait_for_line(self, start: str) -> None:
        wait_until(self.clock, "start the app", f"the line {start!r}", self.program.output,
            lambda output: start in output, START_SECONDS, self.program.require_running)

    # The processes of the window, of its page and of the copy that still run.
    def running(self) -> list[psutil.Process]:
        return [process for process in self.started if process.is_running()]

    # Waits until none of them runs.
    def wait_for_end(self, step: str) -> None:
        wait_until(self.clock, step, "no process of the app", self.running, lambda running: running == [],
            WAIT_SECONDS)

    # Waits until the program ended by itself and none of them runs.
    def wait_for_own_end(self, step: str) -> None:
        self.assertEqual(0, self.program.wait(WAIT_SECONDS))
        self.wait_for_end(step)

    # A program that a debugger ends takes the window, its page and the copy along.
    def test_the_window_ends_with_the_program(self) -> None:
        psutil.Process(self.program.process_id).kill()
        self.wait_for_end("end the program")

    # A window that the user closes ends the program, and with it the debugging.
    def test_the_program_ends_with_the_window(self) -> None:
        window, = [handle for handle in shown_windows({self.host.pid})
            if win32.window_class(handle) != MESSAGE_WINDOW_CLASS]
        win32.post_close(window)
        self.wait_for_own_end("close the window")

    # The program does the work, and the copy only passes it on. So the program loses its page with the copy and ends.
    # It would run on beside a copy that answers the page itself, in which no breakpoint stops.
    def test_the_program_ends_with_the_copy(self) -> None:
        copy, = dotnet_programs(self.host)
        copy.kill()
        self.wait_for_own_end("end the copy")


if __name__ == "__main__":
    run_live_tests(RUN_SECONDS)