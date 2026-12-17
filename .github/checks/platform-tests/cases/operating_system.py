from enum import Enum


# The system a target runs on, which decides the app's shortcut keys.
class OperatingSystem(Enum):
    WINDOWS = "Windows"
    MACOS = "macOS"
    LINUX = "Linux"
