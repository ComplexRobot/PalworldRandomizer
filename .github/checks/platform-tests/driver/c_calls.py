from typing import Any


# Declares the result and argument types of a call into a library of the system and returns the call.
def declare(function: Any, result: type | None, *arguments: type) -> Any:
    function.restype = result
    function.argtypes = arguments
    return function
