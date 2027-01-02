# The systems of the runners on which the steps of system_checks.py run.
import enum


# A system, by its name in RUNNER_OS.
class System(enum.StrEnum):
    WINDOWS = "Windows"
    LINUX = "Linux"
    MACOS = "macOS"
