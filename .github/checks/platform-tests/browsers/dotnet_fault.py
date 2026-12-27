from enum import Enum


# What the test server does to the .NET of the page.
class DotnetFault(Enum):
    # It answers 404 for the script that starts .NET.
    REFUSED = "refused"
    # It breaks the connection in the middle of the WebAssembly file of .NET.
    BROKEN = "broken"
    # It sends every file, but the script that starts .NET late.
    LATE = "late"
