# Contract tests of how the profile of a browser goes when a process still has one of its files open, on stand-ins for
# processes and without psutil, which the job of these tests lacks on Linux and Windows.
import sys
import unittest
from pathlib import Path
from unittest import mock

from browsers.browser_programs import CHROME_LOG, chrome
from driver.driver_error import DriverError
from fakes.fake_clock import FakeClock


# The error of psutil for a process that ended.
class _ProcessEndedError(Exception):
    pass


psutil = mock.Mock(Error=_ProcessEndedError, NoSuchProcess=_ProcessEndedError)
psutil.wait_procs.return_value = ([], [])

with mock.patch.dict(sys.modules, {"psutil": psutil}):
    from browsers import profile_processes

HOLDER, ENDED = 12, 34


# The process of the id, of which that of ENDED has ended.
def process(process_id: int) -> mock.Mock:
    if process_id == ENDED:
        raise _ProcessEndedError("it has ended")

    running = mock.Mock()
    running.name.return_value = "chrome.exe"
    running.cmdline.return_value = ["chrome.exe", "--type=utility"]
    running.children.return_value = []
    return running


# The end of a browser whose log a process has open.
class ProfileProcessesTests(unittest.TestCase):
    # Starts a browser on stand-ins. The system refuses to delete its profile as often as refusals says.
    def setUp(self) -> None:
        self.refusals = 0
        self.asked: list[Path] = []
        self.unknown = False
        psutil.Process.side_effect = process
        self.enterContext(mock.patch.object(profile_processes.subprocess, "Popen"))
        remove = profile_processes.shutil.rmtree

        # Deletes the profile, or refuses it because of its log.
        def delete(folder: Path) -> None:
            if self.refusals > 0:
                self.refusals -= 1
                raise PermissionError(13, "in use", str(folder / CHROME_LOG))

            remove(folder)

        # Notes the file, and returns the processes that have it open, or fails while they are unknown.
        def holders(file: Path) -> tuple[int, ...]:
            self.asked.append(file)

            if self.unknown:
                raise DriverError("RmGetList failed")

            return HOLDER, ENDED

        self.enterContext(mock.patch.object(profile_processes.shutil, "rmtree", delete))
        self.processes = profile_processes.ProfileProcesses(chrome(Path("chrome")), FakeClock(), holders)
        self.processes.start("about:blank")
        self.addCleanup(self.processes.stop)

    # The profile goes once the process closes the log, and nothing asks which process that was.
    def test_the_profile_goes_once_its_log_is_closed(self) -> None:
        self.refusals = 2

        self.processes.stop()

        self.assertEqual((0, []), (self.refusals, self.asked))

    # A fault: the process keeps the log open. The failure names the file and the processes.
    def test_a_profile_that_stays_names_the_processes(self) -> None:
        self.refusals = sys.maxsize
        self.addCleanup(setattr, self, "refusals", 0)

        with self.assertRaisesRegex(DriverError, r"could not be deleted: .*in use.* these processes that have "
            r"chrome_debug\.log open: chrome\.exe \(12\) --type=utility; the process 34, .*: it has ended\.$"):
            self.processes.stop()

        self.assertEqual([CHROME_LOG], [file.name for file in self.asked])

    # A fault: the system does not name the processes either. The failure still tells why the profile stays.
    def test_a_profile_that_stays_tells_why_without_the_processes(self) -> None:
        self.refusals = sys.maxsize
        self.unknown = True
        self.addCleanup(setattr, self, "refusals", 0)

        with self.assertRaisesRegex(DriverError, "could not be deleted: .*in use.* open: RmGetList failed"):
            self.processes.stop()
