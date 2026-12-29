from collections.abc import Callable
from pathlib import Path

from cases.operating_system import OperatingSystem
from cases.other_window import OtherWindow
from desktop.desktop_system import DesktopSystem
from desktop.mac_frame import MacFrame
from desktop.system_traits import REMOVED_LIBRARY, SystemTraits
from driver.desktop_target import DesktopTarget
from driver.input_device import InputDevice
from driver.rectangle import Rectangle
from macos.accessibility import Accessibility
from macos.app_only_input_device import AppOnlyInputDevice
from macos.app_window import AppWindow
from macos.core_foundation import CoreFoundation
from macos.core_graphics import CoreGraphics
from macos.exact_clock import ExactClock
from macos.mac_app_process import MacAppProcess
from macos.mac_file_dialog import MacFileDialog, mac_file_dialog
from macos.mac_other_window import MacOtherWindow
from macos.mac_target import mac_target
from macos.quartz_input_device import SHORT_EVENT_GAP_SECONDS, QuartzInputDevice
from macos.visible_area import read_visible_area


# macOS with its menu bar and its Dock.
class MacSystem(DesktopSystem[MacAppProcess]):
    # DesktopSystem: the traits of macOS. A crash of the .NET program can lay a message over the app, so no test damages
    # a library with which that program crashes. A press keeps clear of the edge at the top that resizes the window, and
    # the system misses each side of half of the screen by a point.
    @property
    def traits(self) -> SystemTraits:
        return SystemTraits(OperatingSystem.MACOS, "osx-arm64", edge_hold=0, top_inset=5, half_error=1,
            damaged_libraries=(REMOVED_LIBRARY,))

    # DesktopSystem: the frame of the system.
    def frame(self, target: DesktopTarget[MacAppProcess]) -> MacFrame:
        return MacFrame(self.free_area, target.app.place_window, self._clock)

    # DesktopSystem: the macOS driver.
    def new_target(self, executable: Path) -> DesktopTarget[MacAppProcess]:
        return mac_target(executable, self._clock)

    # DesktopSystem: input without the check of the driver, which refuses a press on the window of another program.
    def free_input_device(self, target: DesktopTarget[MacAppProcess]) -> InputDevice:
        return QuartzInputDevice(CoreGraphics(CoreFoundation()), self._clock)

    # DesktopSystem: a clock whose short waits last no longer than told.
    def quick_clock(self) -> ExactClock:
        return ExactClock()

    # DesktopSystem: the driver's input with a shorter pause after each event, because the pauses of the keys would
    # otherwise take longer than the answer of the app.
    def quick_input_device(self, target: DesktopTarget[MacAppProcess]) -> InputDevice:
        core = CoreFoundation()
        return AppOnlyInputDevice(CoreGraphics(core), self.quick_clock(), Accessibility(core, self._clock), target.app,
            SHORT_EVENT_GAP_SECONDS)

    # DesktopSystem: the sheet of macOS.
    def file_dialog(self, target: DesktopTarget[MacAppProcess]) -> MacFileDialog:
        core = CoreFoundation()
        accessibility = Accessibility(core, self._clock)
        return mac_file_dialog(accessibility, core, AppWindow(accessibility, core, target.app),
            self.free_input_device(target), self._clock)

    # DesktopSystem: a window of the script runner of macOS.
    def other_window(self) -> OtherWindow:
        return MacOtherWindow(self._clock, Accessibility(CoreFoundation(), self._clock))

    # DesktopSystem: all but the menu bar and the Dock.
    def free_area(self) -> Rectangle:
        return read_visible_area()

    # DesktopSystem: leaves the area as it is, because the screen of the hosted Macs is too low anyway.
    def shrink_free_area(self, defer: Callable[..., object]) -> float:
        return 1
