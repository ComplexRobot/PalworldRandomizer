from collections.abc import Callable
from pathlib import Path

from cases.operating_system import OperatingSystem
from cases.other_window import OtherWindow
from desktop.desktop_system import DesktopSystem
from desktop.mac_frame import MacFrame
from desktop.system_traits import REMOVED_LIBRARY, SystemTraits
from desktop.window_frame import WindowFrame
from driver.app_messages import AppMessages
from driver.desktop_target import DesktopTarget
from driver.input_device import InputDevice
from driver.rectangle import Rectangle
from macos.core_foundation import CoreFoundation
from macos.core_graphics import CoreGraphics
from macos.mac_messages import mac_messages
from macos.mac_other_window import MacOtherWindow
from macos.mac_target import mac_target
from macos.quartz_input_device import QuartzInputDevice
from macos.visible_area import read_visible_area


# macOS with its menu bar and its Dock.
class MacSystem(DesktopSystem):
    # DesktopSystem: the traits of macOS. A crash of the .NET program can lay a message over the app, so no test damages
    # a library with which that program crashes. The page shows its UI only once the window is back, so a minimized one
    # stays so for longer than the host waits for the UI. A press keeps clear of the edge at the top that resizes the
    # window, and the system misses each side of half of the screen by a point.
    @property
    def traits(self) -> SystemTraits:
        return SystemTraits(OperatingSystem.MACOS, "osx-arm64", splash_minimized_seconds=65, edge_hold=0, top_inset=5,
            half_error=1, damaged_libraries=(REMOVED_LIBRARY,))

    # DesktopSystem: the frame of the system.
    @property
    def frame(self) -> WindowFrame:
        return MacFrame(self.free_area)

    # DesktopSystem: the macOS driver.
    def new_target(self, executable: Path) -> DesktopTarget:
        return mac_target(executable, self._clock)

    # DesktopSystem: input without the check of the driver, which refuses a press on the window of another program.
    def free_input_device(self, target: DesktopTarget) -> InputDevice:
        return QuartzInputDevice(CoreGraphics(CoreFoundation()), self._clock)

    # DesktopSystem: the alerts of macOS.
    def messages(self, process_id: int) -> AppMessages:
        return mac_messages(self._clock)

    # DesktopSystem: a window of the script runner of macOS.
    def other_window(self) -> OtherWindow:
        return MacOtherWindow()

    # DesktopSystem: all but the menu bar and the Dock.
    def free_area(self) -> Rectangle:
        return read_visible_area()

    # DesktopSystem: leaves the area as it is, because the screen of the hosted Macs is too low anyway.
    def shrink_free_area(self, defer: Callable[..., object]) -> float:
        return 1
