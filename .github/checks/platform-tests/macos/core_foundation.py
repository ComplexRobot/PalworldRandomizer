import ctypes
from ctypes import c_bool, c_char_p, c_double, c_int64, c_long, c_uint32, c_ulong, c_void_p

from driver.c_calls import declare
from driver.driver_error import DriverError

PATH = "/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation"
UTF8 = 0x08000100
NUMBER_INT64 = 4
NUMBER_DOUBLE = 13


# The CoreFoundation calls the driver needs: making and releasing strings and arrays, comparing objects and turning
# strings, numbers, booleans, arrays and dictionaries into Python values.
class CoreFoundation:
    # Loads the framework and declares the calls.
    def __init__(self) -> None:
        library = ctypes.CDLL(PATH)
        self._library = library
        declare(library.CFRelease, None, c_void_p)
        declare(library.CFEqual, c_bool, c_void_p, c_void_p)
        declare(library.CFGetTypeID, c_ulong, c_void_p)
        declare(library.CFStringCreateWithCString, c_void_p, c_void_p, c_char_p, c_uint32)
        declare(library.CFStringGetLength, c_long, c_void_p)
        declare(library.CFStringGetMaximumSizeForEncoding, c_long, c_long, c_uint32)
        declare(library.CFStringGetCString, c_bool, c_void_p, c_char_p, c_long, c_uint32)
        declare(library.CFNumberIsFloatType, c_bool, c_void_p)
        declare(library.CFNumberGetValue, c_bool, c_void_p, c_long, c_void_p)
        declare(library.CFBooleanGetValue, c_bool, c_void_p)
        declare(library.CFArrayCreate, c_void_p, c_void_p, ctypes.POINTER(c_void_p), c_long, c_void_p)
        declare(library.CFArrayGetCount, c_long, c_void_p)
        declare(library.CFArrayGetValueAtIndex, c_void_p, c_void_p, c_long)
        declare(library.CFDictionaryGetCount, c_long, c_void_p)
        declare(library.CFDictionaryGetKeysAndValues, None, c_void_p, ctypes.POINTER(c_void_p),
            ctypes.POINTER(c_void_p))

        for name in ("CFStringGetTypeID", "CFNumberGetTypeID", "CFBooleanGetTypeID", "CFArrayGetTypeID",
            "CFDictionaryGetTypeID"):
            declare(getattr(library, name), c_ulong)

        self._array_callbacks = ctypes.addressof(ctypes.c_char.in_dll(library, "kCFTypeArrayCallBacks"))
        self.true = c_void_p.in_dll(library, "kCFBooleanTrue").value
        self.false = c_void_p.in_dll(library, "kCFBooleanFalse").value
        self._converters = {
            library.CFStringGetTypeID(): self._string_value,
            library.CFNumberGetTypeID(): self._number_value,
            library.CFBooleanGetTypeID(): lambda reference: bool(library.CFBooleanGetValue(reference)),
            library.CFArrayGetTypeID(): lambda reference: [self.to_python(item) for item in self.items(reference)],
            library.CFDictionaryGetTypeID(): self._dictionary_value,
        }

    # A new string with the text. The caller releases it.
    def string(self, text: str) -> int:
        return self._library.CFStringCreateWithCString(None, text.encode("utf-8"), UTF8)

    # A new array of the strings with the texts. The caller releases it.
    def string_array(self, texts: tuple[str, ...]) -> int:
        strings = [self.string(text) for text in texts]

        try:
            values = (c_void_p * len(strings))(*strings)
            return self._library.CFArrayCreate(None, values, len(strings), self._array_callbacks)
        finally:
            for string in strings:
                self.release(string)

    # Releases an object the caller owns. Does nothing for none.
    def release(self, reference: int | None) -> None:
        if reference:
            self._library.CFRelease(reference)

    # Whether the two objects are equal.
    def equal(self, first: int, second: int) -> bool:
        return bool(self._library.CFEqual(first, second))

    # The type of the object.
    def type_id(self, reference: int) -> int:
        return self._library.CFGetTypeID(reference)

    # The objects the array holds, which the array owns.
    def items(self, array: int) -> list[int]:
        return [self._library.CFArrayGetValueAtIndex(array, index)
            for index in range(self._library.CFArrayGetCount(array))]

    # The object as a Python value: a str, int, float, bool, list or dict. Returns the reference itself for an object
    # of any other type.
    def to_python(self, reference: int | None) -> object:
        if not reference:
            return None

        convert = self._converters.get(self.type_id(reference))
        return reference if convert is None else convert(reference)

    # The text of the string. Fails when it is no valid text.
    def _string_value(self, reference: int) -> str:
        size = self._library.CFStringGetMaximumSizeForEncoding(self._library.CFStringGetLength(reference), UTF8) + 1
        buffer = ctypes.create_string_buffer(size)

        if not self._library.CFStringGetCString(reference, buffer, size, UTF8):
            raise DriverError("the system could not give a string as UTF-8")

        return buffer.value.decode("utf-8")

    # The value of the number, a float for a number of a floating type. Fails when the number does not fit.
    def _number_value(self, reference: int) -> int | float:
        is_float = self._library.CFNumberIsFloatType(reference)
        value, kind = (c_double(), NUMBER_DOUBLE) if is_float else (c_int64(), NUMBER_INT64)

        if not self._library.CFNumberGetValue(reference, kind, ctypes.byref(value)):
            raise DriverError("the system could not give a number without a loss")

        return value.value

    # The entries of the dictionary, keys and values turned into Python values.
    def _dictionary_value(self, reference: int) -> dict[object, object]:
        count = self._library.CFDictionaryGetCount(reference)
        keys = (c_void_p * count)()
        values = (c_void_p * count)()
        self._library.CFDictionaryGetKeysAndValues(reference, keys, values)
        return {self.to_python(key): self.to_python(value) for key, value in zip(keys, values)}
