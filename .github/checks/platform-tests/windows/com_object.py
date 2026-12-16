from __future__ import annotations

import ctypes
from types import TracebackType
from typing import Self

from driver.driver_error import DriverError
from windows import com

RELEASE = 2

type Argument = tuple[type, object]


# One reference to a COM interface, whose methods are called by their place in its method table. A with statement
# releases the reference at its end.
class ComObject:
    # Holds the reference at the address to the interface of the name.
    def __init__(self, address: int, interface: str) -> None:
        self._address = address
        self._interface = interface

    # A new object of the class with one reference to the interface of the id and name.
    @classmethod
    def create(cls, class_id: str, interface_id: str, interface: str) -> Self:
        return cls(com.create_instance(class_id, interface_id), interface)

    # The address of the reference, for passing the object to a method.
    @property
    def pointer(self) -> ctypes.c_void_p:
        return ctypes.c_void_p(self._address)

    # Returns the object.
    def __enter__(self) -> Self:
        return self

    # Releases the reference.
    def __exit__(self, kind: type[BaseException] | None, failure: BaseException | None,
        traceback: TracebackType | None) -> None:
        self.release()

    # Calls the method at the index of the method table with the arguments, each a ctypes type and a value. Fails
    # when the method reports a failure.
    def call(self, index: int, method: str, *arguments: Argument) -> None:
        prototype = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *(kind for kind, _ in arguments))
        result = prototype(self._method(index))(self.pointer, *(value for _, value in arguments))
        com.check(result, f"{self._interface}.{method}")

    # Calls the method, whose last parameter receives a value of the ctypes type, and returns that value.
    def get_value[Value](self, index: int, method: str, kind: type[Value], *arguments: Argument) -> Value:
        value = kind()
        self.call(index, method, *arguments, (ctypes.c_void_p, ctypes.byref(value)))
        return value

    # Calls the method, whose last parameter receives a reference to the interface of the name, and returns it. Fails
    # when the method gives no object.
    def get_object(self, index: int, method: str, interface: str, *arguments: Argument) -> ComObject:
        found = self.get_optional_object(index, method, interface, *arguments)

        if found is None:
            raise DriverError(f"{self._interface}.{method} gave no {interface}")

        return found

    # Calls the method like get_object, and returns None when the method gives no object.
    def get_optional_object(self, index: int, method: str, interface: str, *arguments: Argument) -> ComObject | None:
        address = self.get_value(index, method, ctypes.c_void_p, *arguments).value
        return ComObject(address, interface) if address else None

    # Releases the reference. Does nothing when it is released already.
    def release(self) -> None:
        if self._address:
            ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(self._method(RELEASE))(self.pointer)
            self._address = 0

    # The address of the method at the index of the method table.
    def _method(self, index: int) -> int:
        table = ctypes.cast(self._address, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        return table[index]
