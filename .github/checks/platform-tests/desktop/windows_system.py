from collections.abc import Callable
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
from windows import win32
from windows.display_scale import NEXT_SCALE, NEXT_SCALE_STEP, set_display_scale
from windows.windows_messages import windows_messages
from windows.windows_other_window import WindowsOtherWindow
from windows.windows_target import windows_target


# Windows, on whose hosted machines the display takes a larger scale.
class WindowsSystem(DesktopSystem):
    # DesktopSystem: the traits of Windows. Tauri counts the way of an edge from where the pointer is once the press has
    # reached it, a moment after the press.
    @property
    def traits(self) -> SystemTraits:
        return SystemTraits(OperatingSystem.WINDOWS, "win-x64", splash_minimized_seconds=1, edge_hold=0.05,
            top_inset=1)

    # DesktopSystem: the frame that the page draws.
    @property
    def frame(self) -> WindowFrame:
        return DrawnFrame(self.free_area)

    # DesktopSystem: the Windows driver.
    def new_target(self, executable: Path) -> DesktopTarget:
        return windows_target(executable, self._clock)

    # DesktopSystem: the input of the driver.
    def free_input_device(self, target: DesktopTarget) -> InputDevice:
        return target.input_device

    # DesktopSystem: the dialogs of the app.
    def messages(self, process_id: int) -> AppMessages:
        return windows_messages(process_id, self._clock)

    # DesktopSystem: a pop-up window of the test process.
    def other_window(self) -> OtherWindow | None:
        return WindowsOtherWindow()

    # DesktopSystem: all but the taskbar.
    def free_area(self) -> Rectangle:
        return win32.work_area()

    # DesktopSystem: sets the next larger scale of the display.
    def shrink_free_area(self, defer: Callable[..., object]) -> float:
        before = self.free_area()
        defer(set_display_scale, set_display_scale(NEXT_SCALE_STEP))
        self._wait_for_other_area(before)
        return NEXT_SCALE
