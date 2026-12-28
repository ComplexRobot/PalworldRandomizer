from collections.abc import Iterator
from contextlib import contextmanager

from Xlib import X
from Xlib.display import Display
from Xlib.error import BadWindow, ConnectionClosedError, DisplayError, XError
from Xlib.protocol.event import ClientMessage
from Xlib.xobject.drawable import Window

from driver.driver_error import DriverError
from driver.point import Point
from driver.rectangle import Rectangle

XTEST = "XTEST"
UTF8_STRING = "UTF8_STRING"

# The bits of each value of a message to the window manager, and the number of its values.
MESSAGE_BITS = 32
MESSAGE_VALUES = 5


# The connection to the X server that DISPLAY names: reads windows and their properties, and sends input through the
# XTEST extension as the X server's own input. Raises a DriverError that names the call for every error the X server
# or the connection reports, also for an error the X server sends back later for a request that has no reply.
class XServer:
    # Connects to the X server. Fails when it has no XTEST extension.
    def __init__(self) -> None:
        self._errors: list[str] = []

        with x_call("connect to the X server"):
            self._display = Display()

        if not self._display.has_extension(XTEST):
            raise DriverError(f"the X server {self._display.get_display_name()} has no {XTEST} extension")

        self._display.set_error_handler(lambda error, request: self._errors.append(f"{error}"))
        self._root = self._display.screen().root

    # Closes the connection.
    def close(self) -> None:
        self._display.close()

    # The 32-bit values of the property, such as windows or atoms, on the window, or on the root window when window is
    # None. Empty when the window has no such property.
    def values(self, name: str, window: int | None = None) -> tuple[int, ...]:
        with x_call(f"read {name}"):
            return self._values(name, self._window(window))

    # The 32-bit values of the property on the window as values reads them, or None when the window no longer exists,
    # as a window in a list read a moment before can.
    def values_unless_gone(self, name: str, window: int) -> tuple[int, ...] | None:
        with x_call(f"read {name}"):
            try:
                return self._values(name, self._window(window))
            except BadWindow:
                return None

    # The UTF-8 text of the property on the window, empty when the window has no such property.
    def text(self, name: str, window: int) -> str:
        with x_call(f"read {name}"):
            found = self._window(window).get_full_property(self._display.intern_atom(name),
                self._display.intern_atom(UTF8_STRING))

        return "" if found is None else bytes(found.value).decode("utf-8")

    # Sends the window manager the message of the name about the window, as a taskbar does. The message starts with the
    # values.
    def ask_manager(self, name: str, window: int, *values: int) -> None:
        data = (MESSAGE_BITS, [*values, *[0] * (MESSAGE_VALUES - len(values))])

        with x_call(f"send {name}"):
            message = ClientMessage(window=self._window(window), client_type=self._display.intern_atom(name), data=data)
            self._root.send_event(message, X.SubstructureRedirectMask | X.SubstructureNotifyMask)
            self._display.sync()

    # Asks for the bounds of the window, which the window manager then gives it as far as the window allows them.
    def place(self, window: int, bounds: Rectangle) -> None:
        with x_call(f"place window {window:#x}"):
            self._window(window).configure(x=round(bounds.left), y=round(bounds.top), width=round(bounds.width),
                height=round(bounds.height))
            self._display.sync()

    # The number of the atom with the name.
    def atom(self, name: str) -> int:
        with x_call(f"look up the atom {name}"):
            return self._display.intern_atom(name)

    # Whether the window and every window that holds it are mapped, so that the X server shows it.
    def is_viewable(self, window: int) -> bool:
        with x_call(f"read the map state of window {window:#x}"):
            return self._window(window).get_attributes().map_state == X.IsViewable

    # The window that has the X server's input focus, None when no window has it or the focus follows the pointer.
    def input_focus(self) -> int | None:
        with x_call("read the input focus"):
            focus = self._display.get_input_focus().focus

        return focus.id if isinstance(focus, Window) else None

    # Whether the window is the ancestor or lies inside it.
    def is_within(self, window: int, ancestor: int) -> bool:
        current = window

        with x_call(f"read the parents of window {window:#x}"):
            while current not in (ancestor, self._root.id):
                current = self._window(current).query_tree().parent.id

        return current == ancestor

    # The window's area on the screen.
    def bounds(self, window: int) -> Rectangle:
        with x_call(f"read the place and size of window {window:#x}"):
            size = self._window(window).get_geometry()
            place = self._root.translate_coords(self._window(window), 0, 0)

        return Rectangle(place.x, place.y, size.width, size.height)

    # The top-level window that takes the pointer at the point on the screen, None when none does.
    def window_at(self, point: Point) -> int | None:
        with x_call(f"look for the window at {point}"):
            found = self._root.translate_coords(self._root, round(point.left), round(point.top)).child

        return found.id if isinstance(found, Window) else None

    # Where the pointer is on the screen.
    def pointer_position(self) -> tuple[int, int]:
        with x_call("read the place of the pointer"):
            pointer = self._root.query_pointer()

        return pointer.root_x, pointer.root_y

    # Whether a program holds the mouse, so that each press goes to that program alone. Asks for the mouse with a window
    # that does not show. The X server never gives it to such a window, and says so only while no program holds it.
    def is_mouse_held(self) -> bool:
        with x_call("ask whether a program holds the mouse"):
            window = self._root.create_window(0, 0, 1, 1, 0, X.CopyFromParent)
            answer = window.grab_pointer(False, X.NoEventMask, X.GrabModeAsync, X.GrabModeAsync, X.NONE, X.NONE,
                X.CurrentTime)
            window.destroy()

        return answer != X.GrabNotViewable

    # Sends one input event through XTEST and waits until the X server handled it: a button or key by its number,
    # or a pointer move to the point on the screen.
    def fake_input(self, event_type: int, detail: int = 0, left: int = 0, top: int = 0) -> None:
        with x_call(f"send the input event {event_type} {detail} at {left},{top}"):
            self._display.xtest_fake_input(event_type, detail, x=left, y=top)
            self._display.sync()

        if self._errors:
            errors = " | ".join(self._errors)
            self._errors.clear()
            raise DriverError(f"the X server refused the input event {event_type} {detail}: {errors}")

    # The keycode of the first key that types the keysym and whether that key needs Shift held for it. Fails when no
    # key of the keyboard types it without or with Shift.
    def key(self, keysym: int) -> tuple[int, bool]:
        with x_call(f"look up the keys for the keysym {keysym:#x}"):
            found = [(keycode, index) for keycode, index in self._display.keysym_to_keycodes(keysym) if index < 2]

        if not found:
            raise DriverError(f"no key of the X server's keyboard types the keysym {keysym:#x}")

        keycode, index = found[0]
        return keycode, index == 1

    # The 32-bit values of the property on the window, empty when the window has no such property.
    def _values(self, name: str, window: Window) -> tuple[int, ...]:
        found = window.get_full_property(self._display.intern_atom(name), X.AnyPropertyType)
        return () if found is None else tuple(found.value)

    # The window with the id, or the root window for None.
    def _window(self, window: int | None) -> Window:
        return self._root if window is None else self._display.create_resource_object("window", window)


# Turns an error of the X server or of the connection to it during the block into a DriverError that names the call.
@contextmanager
def x_call(call: str) -> Iterator[None]:
    try:
        yield
    except (XError, ConnectionClosedError, DisplayError) as error:
        raise DriverError(f"{call}: {type(error).__name__}: {error}") from error
