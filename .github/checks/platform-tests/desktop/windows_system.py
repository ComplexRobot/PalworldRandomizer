from collections.abc import Callable
from contextlib import AbstractContextManager
from pathlib import Path

from cases.operating_system import OperatingSystem
from cases.other_window import OtherWindow
from desktop.desktop_system import DesktopSystem
from desktop.system_traits import SystemTraits
from desktop.window_frame import WindowFrame
from desktop.windows_frame import WindowsFrame
from driver.desktop_target import DesktopTarget
from driver.rectangle import Rectangle
from windows import win32
from windows.display_scale import LARGE_SCALE_STEP, NEXT_SCALE, NEXT_SCALE_STEP, set_display_scale
from windows.display_size import set_display_size
from windows.windows_app_process import WindowsAppProcess
from windows.windows_file_dialog import WindowsFileDialog, windows_file_dialog
from windows.windows_other_window import WindowsOtherWindow
from windows.windows_target import windows_target

# The width and height of the one display of the hosted machines that holds the whole window of the app at 150 percent.
LARGE_SIZE = (1600, 1200)


# Windows, on whose hosted machines the display takes a larger scale.
class WindowsSystem(DesktopSystem[WindowsAppProcess]):
    # DesktopSystem: the traits of Windows. Tauri counts the way of an edge from where the pointer is once the press has
    # reached it, a moment after the press.
    @property
    def traits(self) -> SystemTraits:
        return SystemTraits(OperatingSystem.WINDOWS, "win-x64", edge_hold=0.05, top_inset=1)

    # DesktopSystem: the frame on which WebView2 hands the presses on the move area to Windows.
    def frame(self, target: DesktopTarget[WindowsAppProcess]) -> WindowFrame:
        return WindowsFrame(self.free_area, target.app.window_handle)

    # DesktopSystem: the Windows driver.
    def new_target(self, executable: Path) -> DesktopTarget[WindowsAppProcess]:
        return windows_target(executable, self._clock)

    # DesktopSystem: the dialog of Windows, which the process of the app opens.
    def file_dialog(self, target: DesktopTarget[WindowsAppProcess]) -> WindowsFileDialog:
        return windows_file_dialog(lambda handle: win32.window_process_id(handle) == target.app.process_id,
            target.input_device, self._clock)

    # DesktopSystem: a pop-up window of the test process.
    def other_window(self) -> OtherWindow:
        return WindowsOtherWindow()

    # DesktopSystem: holds the file open without sharing it, as another program can.
    def unreadable(self, file: Path) -> AbstractContextManager[None]:
        return win32.held_file(file)

    # DesktopSystem: all but the taskbar.
    def free_area(self) -> Rectangle:
        return win32.work_area()

    # DesktopSystem: sets the next larger scale of the display.
    def shrink_free_area(self, defer: Callable[..., object]) -> float:
        self._set_scale(NEXT_SCALE_STEP, defer)
        return NEXT_SCALE

    # Gives the display 150 percent and a size at which it still holds the whole window of the app, and hands defer what
    # undoes both.
    def enlarge_display(self, defer: Callable[..., object]) -> None:
        before = self.free_area()
        defer(set_display_size, set_display_size(LARGE_SIZE))
        self._wait_for_other_area(before)
        self._set_scale(LARGE_SCALE_STEP, defer)

    # Sets the scale of the display, hands defer what undoes that, and waits until the taskbar has its new height.
    def _set_scale(self, step: int, defer: Callable[..., object]) -> None:
        before = self.free_area()
        defer(set_display_scale, set_display_scale(step))
        self._wait_for_other_area(before)
