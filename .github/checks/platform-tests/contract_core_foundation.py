# Contract tests of the values that the macOS driver takes from the system when a conversion fails. They run the
# driver's own code on every system, on a stand-in for the framework.
import unittest
from unittest import mock

from driver.driver_error import DriverError
from macos.core_foundation import CoreFoundation

STRING_TYPE = 1
NUMBER_TYPE = 2


# The conversion of a string and of a number.
class CoreFoundationTests(unittest.TestCase):
    # A fault: the system cannot convert the value. The read fails, so that no control seems to have no name.
    def test_a_value_that_the_system_cannot_convert_fails_the_read(self) -> None:
        core = object.__new__(CoreFoundation)
        core._library = mock.Mock()
        core._library.CFStringGetMaximumSizeForEncoding.return_value = 8
        core._library.CFStringGetCString.return_value = False
        core._library.CFNumberIsFloatType.return_value = False
        core._library.CFNumberGetValue.return_value = False
        core._converters = {STRING_TYPE: core._string_value, NUMBER_TYPE: core._number_value}

        for kind, name in ((STRING_TYPE, "string"), (NUMBER_TYPE, "number")):
            core._library.CFGetTypeID.return_value = kind

            with self.subTest(name=name), self.assertRaisesRegex(DriverError, f"could not give a {name}"):
                core.to_python(1)
