import ctypes
from collections.abc import Iterator
from contextlib import contextmanager
from ctypes import c_bool, c_double, c_float, c_int32, c_long, c_uint32, c_ulong, c_void_p

from driver.driver_error import DriverError
from driver.permission_refused import PermissionRefused
from driver.rectangle import Rectangle
from macos.c_calls import declare
from macos.core_foundation import CoreFoundation
from macos.no_answer import NoAnswer

PATH = "/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices"
PERMISSION = "Accessibility"
SUCCESS = 0
API_DISABLED = -25211
INVALID_ELEMENT = -25202
CANNOT_COMPLETE = -25204
VALUE_POINT = 1
VALUE_SIZE = 2
VALUE_RANGE = 4
POSITION = "AXPosition"
SIZE = "AXSize"
MESSAGING_TIMEOUT_SECONDS = 5.0

type Element = int


# The accessibility calls the driver needs, through which the system reports each app's elements. An element is a
# reference the caller releases when it made it, and one that the values of attributes owns otherwise. Fails with
# PermissionRefused when the system refuses the Accessibility permission, with NoAnswer when the app does not answer,
# and with DriverError for every other failed call.
class Accessibility:
    # Loads the framework and declares the calls.
    def __init__(self, core: CoreFoundation) -> None:
        library = ctypes.CDLL(PATH)
        self._library = library
        self._core = core
        declare(library.AXIsProcessTrusted, c_bool)
        declare(library.AXUIElementCreateApplication, c_void_p, c_int32)
        declare(library.AXUIElementSetMessagingTimeout, c_int32, c_void_p, c_float)
        declare(library.AXUIElementCopyMultipleAttributeValues, c_int32, c_void_p, c_void_p, c_uint32,
            ctypes.POINTER(c_void_p))
        declare(library.AXUIElementSetAttributeValue, c_int32, c_void_p, c_void_p, c_void_p)
        declare(library.AXValueGetTypeID, c_ulong)
        declare(library.AXValueGetType, c_uint32, c_void_p)
        declare(library.AXValueGetValue, c_bool, c_void_p, c_uint32, c_void_p)
        declare(library.AXValueCreate, c_void_p, c_uint32, c_void_p)
        self._value_type = library.AXValueGetTypeID()
        self._decoders = {VALUE_POINT: (c_double, 2), VALUE_SIZE: (c_double, 2), VALUE_RANGE: (c_long, 2)}

    # Whether the system grants this process the Accessibility permission.
    def is_trusted(self) -> bool:
        return bool(self._library.AXIsProcessTrusted())

    # Fails with PermissionRefused unless the system grants this process the Accessibility permission.
    def require_trust(self) -> None:
        if not self.is_trusted():
            raise PermissionRefused(PERMISSION)

    # The element of the app with the process id, released when the block ends.
    @contextmanager
    def application(self, process_id: int) -> Iterator[Element]:
        element = self._library.AXUIElementCreateApplication(process_id)
        self._library.AXUIElementSetMessagingTimeout(element, MESSAGING_TIMEOUT_SECONDS)

        try:
            yield element
        finally:
            self._core.release(element)

    # The attributes of the element by name, for the time of the block. Each value is a Python value, a tuple of two
    # numbers for a point, size or range, an element for an element, a list for an array, and None for an attribute
    # the element lacks. Elements in the values stay valid only for the time of the block. Returns None for an
    # element that no longer exists.
    @contextmanager
    def attributes(self, element: Element, names: tuple[str, ...]) -> Iterator[dict[str, object] | None]:
        array = self._core.string_array(names)
        values = c_void_p()

        try:
            error = self._library.AXUIElementCopyMultipleAttributeValues(element, array, 0, ctypes.byref(values))
        finally:
            self._core.release(array)

        if error == INVALID_ELEMENT:
            yield None
            return

        self._check(error, "read the attributes " + ", ".join(names))

        try:
            yield {name: self._value(item) for name, item in zip(names, self._core.items(values.value))}
        finally:
            self._core.release(values.value)

    # Sets the attribute of the element to the truth value.
    def set_boolean(self, element: Element, name: str, value: bool) -> None:
        self._set(element, name, self._core.true if value else self._core.false)

    # Moves the element's top left corner to the area's and gives it the area's size.
    def set_place(self, element: Element, area: Rectangle) -> None:
        for name, kind, first, second in ((POSITION, VALUE_POINT, area.left, area.top),
            (SIZE, VALUE_SIZE, area.width, area.height)):
            numbers = (c_double * 2)(first, second)
            value = self._library.AXValueCreate(kind, ctypes.byref(numbers))

            try:
                self._set(element, name, value)
            finally:
                self._core.release(value)

    # Sets the attribute of the element to the value.
    def _set(self, element: Element, name: str, value: int | None) -> None:
        attribute = self._core.string(name)

        try:
            error = self._library.AXUIElementSetAttributeValue(element, attribute, value)
        finally:
            self._core.release(attribute)

        self._check(error, f"set {name}")

    # The value as a Python value, with points, sizes and ranges as tuples and an error in place of a value as None.
    def _value(self, reference: int | None) -> object:
        if not reference or self._core.type_id(reference) != self._value_type:
            return self._core.to_python(reference)

        kind = self._library.AXValueGetType(reference)
        decoder = self._decoders.get(kind)

        if decoder is None:
            return None

        number, count = decoder
        numbers = (number * count)()

        if not self._library.AXValueGetValue(reference, kind, ctypes.byref(numbers)):
            raise DriverError(f"the system gave no value of the accessibility value type {kind}")

        return tuple(numbers)

    # Fails with PermissionRefused for the Accessibility refusal, with NoAnswer when the app did not answer, and with
    # DriverError for every other error.
    def _check(self, error: int, operation: str) -> None:
        if error == API_DISABLED:
            raise PermissionRefused(PERMISSION)

        if error == CANNOT_COMPLETE:
            raise NoAnswer(f"the app gave no answer when asked to {operation}")

        if error != SUCCESS:
            raise DriverError(f"the accessibility interface failed to {operation} with error {error}")
