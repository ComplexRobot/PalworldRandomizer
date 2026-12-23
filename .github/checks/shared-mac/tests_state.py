# How far the newest Tests run of a head is.
import enum


# The run is green, goes on without a failed job or has not begun, was canceled, or has a failed job.
class TestsState(enum.Enum):
    GREEN = enum.auto()
    RUNNING = enum.auto()
    CANCELED = enum.auto()
    RED = enum.auto()
