from abc import ABC, abstractmethod
from collections.abc import Callable
from pathlib import Path

from cases.other_window import OtherWindow
from desktop.limits import WAIT_SECONDS
from desktop.system_traits import SystemTraits
from desktop.window_frame import WindowFrame
from driver.app_messages import AppMessages
from driver.clock import Clock
from driver.desktop_target import DesktopTarget
from driver.input_device import InputDevice
from driver.rectangle import Rectangle
from driver.synchronizer import wait_until

# The seconds for which the desktop comes to rest after its free area changed.
REST_SECONDS = 1.5


# What the live tests of the desktop app need from the system that they run on, one class per system.
class DesktopSystem(ABC):
    # Measures time with the clock.
    def __init__(self, clock: Clock) -> None:
        self._clock = clock

    # The numbers and names of the system.
    @property
    @abstractmethod
    def traits(self) -> SystemTraits:
        pass

    # The frame of the app's window.
    @property
    @abstractmethod
    def frame(self) -> WindowFrame:
        pass

    # A driver for one more start of the app at the executable.
    @abstractmethod
    def new_target(self, executable: Path) -> DesktopTarget:
        pass

    # The input that also reaches the windows of other programs than the one of the target.
    @abstractmethod
    def free_input_device(self, target: DesktopTarget) -> InputDevice:
        pass

    # The messages that the app with the process id shows outside of its page.
    @abstractmethod
    def messages(self, process_id: int) -> AppMessages:
        pass

    # A window of another app, not open yet. None on a system whose driver opens none.
    @abstractmethod
    def other_window(self) -> OtherWindow | None:
        pass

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
        self._clock.sleep(REST_SECONDS)
