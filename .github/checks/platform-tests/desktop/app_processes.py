import ctypes
import sys
from collections.abc import Callable
from pathlib import Path

import psutil

from desktop.dotnet_program import PROGRAM
from driver.systems import MAC, WINDOWS

# The process that runs a page and, on Windows, its argument, which the other processes of WebView2 lack.
PAGE_PROCESS = {WINDOWS: "msedgewebview2.exe", MAC: "com.apple.WebKit.WebContent"}.get(sys.platform,
    "WebKitWebProcess")
PAGE_ARGUMENT = "--type=renderer"

# The start of the argument that the browser process of WebView2 alone lacks and that tells what another one does.
KIND_ARGUMENT = "--type="

# The argument of a process of WebView2 that names the folder of its page, and the file in that folder which the browser
# process holds open.
FOLDER_ARGUMENT = "--user-data-dir="
BROWSER_LOCK = "lockfile"


# The processes that belong to the app: those that it started, and on macOS, which starts those of a web view itself,
# also each one younger than the app whose name starts as that of the page does and for which the system names the same
# responsible program as for the app. Other programs, such as the software update of macOS, open web views at any time
# too, and theirs stay after the app. None once the app ended.
def started_processes(app: psutil.Process) -> list[psutil.Process]:
    try:
        processes = app.children(recursive=True)
        started = app.create_time()
    except psutil.NoSuchProcess:
        return []

    if sys.platform != MAC:
        return processes

    responsible = ctypes.CDLL(None).responsibility_get_pid_responsible_for_pid
    return processes + _accepted(_running_processes(),
        lambda process: process.name().startswith(PAGE_PROCESS.rpartition(".")[0]) and process.create_time() >= started
        and responsible(process.pid) == responsible(app.pid))


# The processes that run the pages of the app. None once the app ended.
def page_processes(app: psutil.Process) -> list[psutil.Process]:
    return _accepted(started_processes(app), _runs_page)


# The .NET programs that the process and those below it started and that still run.
def dotnet_programs(process: psutil.Process) -> list[psutil.Process]:
    return _accepted(process.children(recursive=True), lambda child: child.name().startswith(PROGRAM))


# The browser processes of WebView2 among those that the app started. Each uses the folder of its page.
def browser_processes(app: psutil.Process) -> list[psutil.Process]:
    return _accepted(app.children(recursive=True), lambda process: process.name() == PAGE_PROCESS
        and not any(argument.startswith(KIND_ARGUMENT) for argument in process.cmdline()))


# The folders of the running pages on Windows.
def page_folders() -> set[str]:
    return {argument for process in _running_processes() for argument in _read(process, _folder_arguments, [])}


# The running processes of each app of the executable and of the web views of all apps.
def app_processes(executable: Path) -> list[psutil.Process]:
    return _accepted(_running_processes(),
        lambda process: process.name() == PAGE_PROCESS or process.exe() == str(executable))


# The processes of every running app of the executable, each app with those that belong to it.
def whole_apps(executable: Path) -> list[psutil.Process]:
    apps = _accepted(_running_processes(), lambda process: process.exe() == str(executable))
    return list(dict.fromkeys(process for app in apps for process in (app, *started_processes(app))))


# The name of the process, for most of WebView2 the kind of its work, and its id. The id alone when it ended.
def process_label(process: psutil.Process) -> str:
    return _read(process, lambda running: "-".join([running.name(), *(argument.removeprefix(KIND_ARGUMENT)
        for argument in running.cmdline() if argument.startswith(KIND_ARGUMENT)), str(running.pid)]), str(process.pid))


# Whether the process runs a page.
def _runs_page(process: psutil.Process) -> bool:
    return process.name() == PAGE_PROCESS and (sys.platform != WINDOWS or PAGE_ARGUMENT in process.cmdline())


# The arguments that name the folder of the page that the process runs, none for another process.
def _folder_arguments(process: psutil.Process) -> list[str]:
    return [argument for argument in process.cmdline() if argument.startswith(FOLDER_ARGUMENT)] \
        if _runs_page(process) else []


# The running processes, each with its own name. process_iter() of psutil keeps the names of its last list, also when
# those processes ended and Windows gave their numbers to other ones.
def _running_processes() -> list[psutil.Process]:
    psutil.process_iter.cache_clear()
    return list(psutil.process_iter())


# The processes of the list that accept takes, without those that _read cannot read.
def _accepted(processes: list[psutil.Process], accept: Callable[[psutil.Process], bool]) -> list[psutil.Process]:
    return [process for process in processes if _read(process, accept, False)]


# What read returns for the process. Returns unread for a process that ended after the system listed it, and for one
# that the system lets no other program read.
def _read[Value](process: psutil.Process, read: Callable[[psutil.Process], Value], unread: Value) -> Value:
    try:
        return read(process)
    except psutil.Error:
        return unread
