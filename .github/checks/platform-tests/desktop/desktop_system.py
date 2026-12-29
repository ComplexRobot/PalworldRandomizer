from abc import ABC, abstractmethod
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from stat import S_IMODE

from cases.other_window import OtherWindow
from desktop.drawn_frame import DrawnFrame
from desktop.file_dialog import FileDialog
from desktop.limits import WAIT_SECONDS
from desktop.system_traits import SystemTraits
from desktop.window_frame import WindowFrame
from driver.clock import Clock
from driver.desktop_app import DesktopApp
from driver.desktop_target import DesktopTarget
from driver.input_device import InputDevice
from driver.rectangle import Rectangle
from driver.synchronizer import wait_until

# The seconds for which the desktop comes to rest after its free area changed.
DESKTOP_REST_SECONDS = 1.5


# What the live tests of the desktop app need from the system that they run on, one class per system. App is the type of
# the app's process on it.
class DesktopSystem[App: DesktopApp](ABC):
    # Measures time with the clock.
    def __init__(self, clock: Clock) -> None:
        self._clock = clock

    # Closes what the system keeps open for the test. Does nothing unless the system overrides this.
    def close(self) -> None:
        pass

    # The numbers and names of the system.
    @property
    @abstractmethod
    def traits(self) -> SystemTraits:
        pass

    # The frame of the window of the target. It is the one that the page draws unless the system overrides this.
    def frame(self, target: DesktopTarget[App]) -> WindowFrame:
        return DrawnFrame(self.free_area)

    # A driver for one more start of the app at the executable.
    @abstractmethod
    def new_target(self, executable: Path) -> DesktopTarget[App]:
        pass

    # The input that also reaches the windows of other programs than the one of the target. It is the target's own
    # unless the system overrides this.
    def free_input_device(self, target: DesktopTarget[App]) -> InputDevice:
        return target.input_device

    # The clock for the waits of a test that measures how quickly the app answers. It is that of the other tests unless
    # the system overrides this.
    def quick_clock(self) -> Clock:
        return self._clock

    # The input for such a test of the app of the target. It is the target's own unless the system overrides this.
    def quick_input_device(self, target: DesktopTarget[App]) -> InputDevice:
        return target.input_device

    # The dialog in which the user chooses a file for the app of the target.
    @abstractmethod
    def file_dialog(self, target: DesktopTarget[App]) -> FileDialog:
        pass

    # A window of another app, not open yet.
    @abstractmethod
    def other_window(self) -> OtherWindow:
        pass

    # Keeps the app from reading the file in the block. Takes the permission to read it from everyone unless the system
    # overrides this.
    @contextmanager
    def unreadable(self, file: Path) -> Iterator[None]:
        mode = S_IMODE(file.stat().st_mode)
        file.chmod(0)

        try:
            yield
        finally:
            file.chmod(mode)

    # The area of the screen that the system leaves to windows.
    @abstractmethod
    def free_area(self) -> Rectangle:
        pass

    # Makes that area too low for the height of the app, and hands defer what undoes it. Returns the scale of the
    # display then.
    @abstractmethod
    def shrink_free_area(self, defer: Callable[..., object]) -> float:
        pass

    # Waits until the free area is another one than before and the desktop came to rest.
    def _wait_for_other_area(self, before: Rectangle) -> None:
        wait_until(self._clock, "shrink the free area", f"another area than {before}", self.free_area,
            lambda area: area != before, WAIT_SECONDS)
        self._clock.sleep(DESKTOP_REST_SECONDS)
