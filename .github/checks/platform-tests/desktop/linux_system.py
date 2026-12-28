from collections.abc import Callable
from contextlib import closing
from pathlib import Path

from cases.operating_system import OperatingSystem
from cases.other_window import OtherWindow
from desktop.desktop_system import DesktopSystem
from desktop.linux_frame import LinuxFrame
from desktop.system_traits import SystemTraits
from driver.clock import Clock
from driver.desktop_target import DesktopTarget
from driver.rectangle import Rectangle
from linux.app_windows import AppWindows
from linux.linux_app_process import LinuxAppProcess
from linux.linux_file_dialog import LinuxFileDialog
from linux.linux_other_window import LinuxOtherWindow
from linux.linux_target import linux_target
from linux.panel import Panel
from linux.x_server import XServer

# The heights that a panel of the desktop takes at the top and at the bottom of the screen, which leave less than the
# height of the app.
PANEL_HEIGHTS = (40, 160)


# Linux with the window manager of its session.
class LinuxSystem(DesktopSystem[LinuxAppProcess]):
    # Connects to the X server until close, and measures time with the clock.
    def __init__(self, clock: Clock) -> None:
        super().__init__(clock)
        self._server = XServer()

    # DesktopSystem: closes the connection to the X server.
    def close(self) -> None:
        self._server.close()

    # DesktopSystem: the traits of Linux. The app hands a press on an edge to the window manager, which takes it only
    # when the pointer is still near. Mutter multiplies the width of a moved window by the part of it that lies left of
    # the press, and drops the fraction of the difference to the place of the pointer. WebKitGTK lists no text of a
    # message.
    @property
    def traits(self) -> SystemTraits:
        return SystemTraits(OperatingSystem.LINUX, "linux-x64", edge_hold=0.05, top_inset=1, move_error=1,
            lists_messages=False)

    # DesktopSystem: the frame on which the window manager holds the mouse during a drag.
    def frame(self, target: DesktopTarget[LinuxAppProcess]) -> LinuxFrame:
        return LinuxFrame(self.free_area, self._server.is_mouse_held)

    # DesktopSystem: the Linux driver.
    def new_target(self, executable: Path) -> DesktopTarget[LinuxAppProcess]:
        return linux_target(self._server, executable, self._clock)

    # DesktopSystem: the dialog of GTK.
    def file_dialog(self, target: DesktopTarget[LinuxAppProcess]) -> LinuxFileDialog:
        return LinuxFileDialog(self._server, AppWindows(self._server), target.app, target.input_device, self._clock)

    # DesktopSystem: a plain window of the test process.
    def other_window(self) -> OtherWindow:
        return LinuxOtherWindow(self._server)

    # DesktopSystem: what the window manager says.
    def free_area(self) -> Rectangle:
        with closing(XServer()) as server:
            return Rectangle(*server.values("_NET_WORKAREA")[:4])

    # DesktopSystem: shows a panel.
    def shrink_free_area(self, defer: Callable[..., object]) -> float:
        before = self.free_area()
        defer(Panel(*PANEL_HEIGHTS).close)
        self._wait_for_other_area(before)
        return 1
