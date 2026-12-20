import subprocess
from collections.abc import Callable

from cases.other_window import OtherWindow
from driver.clock import Clock
from driver.driver_error import DriverError
from driver.rectangle import Rectangle
from driver.synchronizer import wait_until
from linux.app_windows import CLIENT_LIST
from linux.x_server import XServer

# The most real seconds the other window takes to show, to take the input focus and to go.
LIMIT_SECONDS = 10

# The program of the other app, from the X11 utilities, and the text its window shows.
PROGRAM = "xmessage"
MESSAGE = "Another window"


# Another app's window: an xmessage process, whose window the window manager shows at the area's place and size and
# activates on the driver's request, so that the X server routes the input there.
class X11OtherWindow(OtherWindow):
    # Reads and asks through the X server, and measures time with the clock.
    def __init__(self, server: XServer, clock: Clock) -> None:
        self._server = server
        self._clock = clock
        self._process: subprocess.Popen[bytes] | None = None
        self._window: int | None = None

    # Starts xmessage over the area, waits until the window manager shows its one new window, asks the window manager
    # to activate it and waits until it has the input focus.
    def open_over(self, area: Rectangle) -> None:
        listed = set(self._server.values(CLIENT_LIST))
        geometry = f"{round(area.width)}x{round(area.height)}+{round(area.left)}+{round(area.top)}"

        try:
            self._process = subprocess.Popen([PROGRAM, "-geometry", geometry, MESSAGE], stdout=subprocess.DEVNULL)
        except OSError as error:
            raise DriverError(f"{PROGRAM} could not be started: {error}") from error

        window = self._wait("a new window of another app shown", lambda: self._shown_windows(listed),
            lambda windows: len(windows) == 1)[0]
        self._window = window
        self._server.activate(window)
        self._wait("the input focus on the other window", self._server.input_focus,
            lambda focus: focus is not None and self._server.is_within(focus, window))

    # Stops xmessage and waits until the window manager no longer lists its window. Does nothing when it is not open.
    def close(self) -> None:
        if self._process is None:
            return

        self._process.kill()
        self._process.wait()
        self._process = None
        window = self._window
        self._window = None

        if window is not None:
            wait_until(self._clock, "close the other window", f"window {window:#x} gone from {CLIENT_LIST}",
                lambda: self._server.values(CLIENT_LIST), lambda listed: window not in listed, LIMIT_SECONDS,
                lambda: None)

    # The windows the window manager lists and the X server shows that were not listed before.
    def _shown_windows(self, listed: set[int]) -> list[int]:
        return [window for window in self._server.values(CLIENT_LIST)
            if window not in listed and self._server.is_viewable(window)]

    # Reads until accept takes the value, for at most LIMIT_SECONDS, and fails as a step of opening the window, also
    # when xmessage exits first.
    def _wait[Value](self, expected: str, read: Callable[[], Value], accept: Callable[[Value], bool]) -> Value:
        return wait_until(self._clock, "open another window", expected, read, accept, LIMIT_SECONDS,
            self._check_running)

    # Fails when xmessage exited.
    def _check_running(self) -> None:
        code = None if self._process is None else self._process.poll()

        if code is not None:
            raise DriverError(f"{PROGRAM} exited with code {code} before its window opened")
