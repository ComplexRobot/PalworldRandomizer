# The parts into which system_checks.py divides its steps.
import enum


# A part, by its name on the command line. The start of system_checks.py says what each one does.
class Part(enum.StrEnum):
    APP = "app"
    APP_CHECKS = "app-checks"
    HOST = "host"
    START = "start"
    DESKTOP = "desktop"
    PLATFORM = "platform"
    BUILT = "built"
    GENERATED_FILES = "generated-files"
