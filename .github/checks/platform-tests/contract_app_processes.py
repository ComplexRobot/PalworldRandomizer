# Contract tests of how the live tests find the processes of the desktop app, on stand-ins for processes and without
# psutil, which the job of these tests lacks on Linux and Windows.
import sys
import unittest
from unittest import mock


# The error of psutil for a process that ended.
class _ProcessEndedError(Exception):
    pass


psutil = mock.Mock(Error=_ProcessEndedError, NoSuchProcess=_ProcessEndedError)

with mock.patch.dict(sys.modules, {"psutil": psutil}):
    from desktop import app_processes

FOLDER = f"{app_processes.FOLDER_ARGUMENT}page"


# A running process with the name and the arguments.
def running(name: str, *arguments: str) -> mock.Mock:
    process = mock.Mock()
    process.name.return_value = name
    process.cmdline.return_value = list(arguments)
    return process


# A process of a page that ends once the call of the method reads it.
def ending(method: str) -> mock.Mock:
    process = running(app_processes.PAGE_PROCESS, app_processes.PAGE_ARGUMENT, FOLDER)
    getattr(process, method).side_effect = _ProcessEndedError
    return process


# The searches among processes of which some end after the system listed them.
class AppProcessesTests(unittest.TestCase):
    # Neither a process that ends before its name is read nor one that ends before its arguments are hides the folder of
    # the page that runs.
    def test_the_folders_of_the_running_pages_are_found(self) -> None:
        page = running(app_processes.PAGE_PROCESS, app_processes.PAGE_ARGUMENT, FOLDER)
        psutil.process_iter.return_value = [ending("name"), ending("cmdline"), page]
        self.assertEqual({FOLDER}, app_processes.page_folders())

    # The one .NET program that runs is found.
    def test_the_running_dotnet_program_is_found(self) -> None:
        program = running(app_processes.PROGRAM)
        app = mock.Mock()
        app.children.return_value = [ending("name"), program]
        self.assertEqual([program], app_processes.dotnet_programs(app))

    # The one browser process that runs is found, and not the process of its page.
    def test_the_running_browser_process_is_found(self) -> None:
        browser = running(app_processes.PAGE_PROCESS, FOLDER)
        page = running(app_processes.PAGE_PROCESS, app_processes.PAGE_ARGUMENT)
        app = mock.Mock()
        app.children.return_value = [ending("name"), ending("cmdline"), browser, page]
        self.assertEqual([browser], app_processes.browser_processes(app))
