from gi.repository import Gio, GLib

from driver.clock import Clock
from driver.mouse_button import MouseButton
from driver.point import Point
from driver.synchronizer import wait_until
from linux.bus_calls import bus_call
from linux.x_server import XServer
from linux.xtest_input_device import XTestInputDevice

NAME = "org.gnome.Mutter.RemoteDesktop"
PATH = "/org/gnome/Mutter/RemoteDesktop"
SESSION = f"{NAME}.Session"
LIMIT_MILLISECONDS = 5000
POINTER_LIMIT_SECONDS = 5
SETTLE_SECONDS = 0.05
# The buttons by the numbers that Linux gives them.
BUTTONS = {MouseButton.LEFT: 0x110, MouseButton.RIGHT: 0x111, MouseButton.MIDDLE: 0x112}
# The number that Mutter gives the axis of a wheel that scrolls down.
WHEEL_AXIS = 0
# A way that is longer than any screen.
FAR = -10000.0


# Whether the session runs Mutter, which offers a pointer of its own on the session bus.
def has_mutter_pointer() -> bool:
    owned, = _call(_session_bus(), "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
        "NameHasOwner", GLib.Variant("(s)", (NAME,)))
    return owned


# Sends the keys through XTEST and the pointer through Mutter's interface for remote desktops, which Mutter handles as
# a mouse of its own. The pointer of XTEST reaches only the X clients of Xwayland, so that Mutter knows of no pressed
# button and takes no drag of a window that a client hands to it.
class MutterInputDevice(XTestInputDevice):
    # Sends the keys through the X server, opens the pointer and waits for it with the clock.
    def __init__(self, server: XServer, clock: Clock) -> None:
        super().__init__(server, clock)
        self._bus = _session_bus()
        self._session, = _call(self._bus, NAME, PATH, NAME, "CreateSession")
        self._is_held = False
        self._pointer = Point(0, 0)
        self._send("Start")

    # Moves the pointer to the point, rounded to whole pixels. The interface takes only distances: a move without a held
    # button starts in the corner of the screen, and one with a held button where the last one ended. The first one is
    # repeated until the X server has the pointer there, because Xwayland knows a new pointer only after a moment. A
    # pointer that already stands at the point goes to the pixel beside it first. While Mutter draws, it can take the
    # moves to the corner and back as one that ends where it began, and then sends Xwayland nothing of a new pointer,
    # not even a click, before the next move.
    def move_pointer(self, point: Point) -> None:
        target = Point(round(point.left), round(point.top))

        if self._is_held:
            self._move_by(target.left - self._pointer.left, target.top - self._pointer.top)
        else:
            if self._server.pointer_position() == (target.left, target.top):
                self._move_from_corner(Point(abs(target.left - 1), target.top))

            self._move_from_corner(target)

        self._pointer = target

    # Presses the button.
    def press_button(self, button: MouseButton) -> None:
        self._is_held = True
        self._send("NotifyPointerButton", GLib.Variant("(ib)", (BUTTONS[button], True)))

    # Releases the button.
    def release_button(self, button: MouseButton) -> None:
        self._is_held = False
        self._send("NotifyPointerButton", GLib.Variant("(ib)", (BUTTONS[button], False)))

    # Turns the wheel by the notches.
    def turn_wheel(self, notches: int) -> None:
        self._send("NotifyPointerAxisDiscrete", GLib.Variant("(ui)", (WHEEL_AXIS, notches)))

    # Moves the pointer through the corner of the screen to the point until the X server has it there.
    def _move_from_corner(self, target: Point) -> None:
        # Moves the pointer once and returns where the X server has it a moment later.
        def move() -> tuple[int, int]:
            self._move_by(FAR, FAR)
            self._move_by(target.left, target.top)
            self._clock.sleep(SETTLE_SECONDS)
            return self._server.pointer_position()

        wait_until(self._clock, "move the pointer", f"the pointer at {target}", move,
            lambda found: found == (target.left, target.top), POINTER_LIMIT_SECONDS)

    # Moves the pointer by the distance.
    def _move_by(self, right: float, down: float) -> None:
        self._send("NotifyPointerMotionRelative", GLib.Variant("(dd)", (right, down)))

    # Calls the method of the open pointer.
    def _send(self, method: str, arguments: GLib.Variant | None = None) -> None:
        _call(self._bus, NAME, self._session, SESSION, method, arguments)


# The connection to the message bus of the session.
def _session_bus() -> Gio.DBusConnection:
    with bus_call("connect to the session bus"):
        return Gio.bus_get_sync(Gio.BusType.SESSION)


# Calls the method of the object on the bus and returns the values of its answer.
def _call(bus: Gio.DBusConnection, name: str, path: str, interface: str, method: str,
    arguments: GLib.Variant | None = None) -> tuple:
    with bus_call(f"{interface}.{method}"):
        return bus.call_sync(name, path, interface, method, arguments, None, Gio.DBusCallFlags.NONE,
            LIMIT_MILLISECONDS, None).unpack()
