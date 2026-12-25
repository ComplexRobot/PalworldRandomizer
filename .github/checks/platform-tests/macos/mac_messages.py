from collections.abc import Iterator
from contextlib import contextmanager

from driver.app_messages import AppMessages
from driver.clock import Clock
from driver.driver_error import DriverError
from driver.no_window_error import NoWindowError
from macos.accessibility import Accessibility, Element
from macos.accessibility_control_reader import AccessibilityControlReader
from macos.control_window import ControlWindow
from macos.core_foundation import CoreFoundation
from macos.core_graphics import CoreGraphics
from macos.quartz_input_device import QuartzInputDevice
from macos.system_alerts import SystemAlerts


# The window of the one alert that macOS shows, whose buttons the tests click without the keys.
class _AlertWindow(ControlWindow):
    # Finds the window among the alerts.
    def __init__(self, alerts: SystemAlerts) -> None:
        self._alerts = alerts

    # ControlWindow: the window of the one alert.
    @contextmanager
    def element(self) -> Iterator[Element]:
        with self._alerts.windows() as windows:
            if not windows:
                raise NoWindowError("macOS shows no alert")

            if len(windows) > 1:
                raise DriverError(f"macOS shows {len(windows)} alerts")

            yield windows[0]

    # ControlWindow: none.
    @contextmanager
    def focused_element(self) -> Iterator[None]:
        yield None


# The messages of an app, which macOS shows for it as alerts without telling whose they are.
def mac_messages(clock: Clock) -> AppMessages:
    core = CoreFoundation()
    accessibility = Accessibility(core, clock)
    graphics = CoreGraphics(core)
    reader = AccessibilityControlReader(accessibility, core, _AlertWindow(SystemAlerts(accessibility, graphics)))
    return AppMessages(reader, QuartzInputDevice(graphics, clock), clock)
