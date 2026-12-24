from collections.abc import Callable
from contextlib import closing
from pathlib import Path

from cases.operating_system import OperatingSystem
from cases.other_window import OtherWindow
from desktop.desktop_system import DesktopSystem
from desktop.drawn_frame import DrawnFrame
from desktop.system_traits import SystemTraits
from desktop.window_frame import WindowFrame
from driver.app_messages import AppMessages
from driver.desktop_target import DesktopTarget
from driver.input_device import InputDevice
from driver.rectangle import Rectangle
from linux.linux_messages import linux_messages
from linux.linux_other_window import LinuxOtherWindow
from linux.linux_target import linux_target
from linux.panel import Panel
from linux.x_server import XServer

# The heights that a panel of the desktop takes at the top and at the bottom of the screen, which leave less than the
# height of the app.
PANEL_HEIGHTS = (40, 160)


# Linux with the window manager of its session.
class LinuxSystem(DesktopSystem):
    # DesktopSystem: the traits of Linux. The page shows its UI only once the window is back, so a minimized one stays
    # so for longer than the host waits for the UI. The app hands a press on an edge to the window manager, which takes
    # it only when the pointer is still near. Mutter multiplies the width of a moved window by the part of it that lies
    # left of the press, and drops the fraction of the difference to the place of the pointer.
    @property
    def traits(self) -> SystemTraits:
        return SystemTraits(OperatingSystem.LINUX, "linux-x64", splash_minimized_seconds=65, edge_hold=0.05,
            top_inset=1, move_error=1)

    # DesktopSystem: the frame that the page draws.
    @property
    def frame(self) -> WindowFrame:
        return DrawnFrame(self.free_area)

    # DesktopSystem: the Linux driver.
    def new_target(self, executable: Path) -> DesktopTarget:
        return linux_target(XServer(), executable, self._clock)

    # DesktopSystem: the input of the driver.
    def free_input_device(self, target: DesktopTarget) -> InputDevice:
        return target.input_device

    # DesktopSystem: the alerts of GTK.
    def messages(self, process_id: int) -> AppMessages:
        return linux_messages(process_id, self._clock)

    # DesktopSystem: a plain window of the test process.
    def other_window(self) -> OtherWindow | None:
        return LinuxOtherWindow(XServer())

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
