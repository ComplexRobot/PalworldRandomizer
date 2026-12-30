import sys
from collections.abc import Callable

import psutil

from desktop.dotnet_program import PROGRAM
from driver.systems import WINDOWS

# The process that runs a page and, on Windows, its argument, which the other processes of WebView2 lack.
PAGE_PROCESS = "msedgewebview2.exe" if sys.platform == WINDOWS else "WebKitWebProcess"
PAGE_ARGUMENT = "--type=renderer"


# The processes that the app started. None once the app ended.
def started_processes(app: psutil.Process) -> list[psutil.Process]:
    try:
        return app.children(recursive=True)
    except psutil.NoSuchProcess:
        return []


# The processes that run the pages of the app. None once the app ended.
def page_processes(app: psutil.Process) -> list[psutil.Process]:
    return _accepted(started_processes(app), _runs_page)


# The .NET programs that the process and those below it started and that still run.
def dotnet_programs(process: psutil.Process) -> list[psutil.Process]:
    return _accepted(process.children(recursive=True), lambda child: child.name().startswith(PROGRAM))


# Whether the process runs a page.
def _runs_page(process: psutil.Process) -> bool:
    return process.name() == PAGE_PROCESS and (sys.platform != WINDOWS or PAGE_ARGUMENT in process.cmdline())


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
