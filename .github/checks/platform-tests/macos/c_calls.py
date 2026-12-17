from typing import Any


# Declares the result and argument types of a call into a system framework.
def declare(function: Any, result: type | None, *arguments: type) -> None:
    function.restype = result
    function.argtypes = list(arguments)
