# How far the newest Tests run of a head is.
import enum


# The run is green, goes on without a failed job, does not exist, was canceled, or has a failed job. GitHub starts no
# run for a head that conflicts with its base branch.
class TestsState(enum.Enum):
    GREEN = enum.auto()
    RUNNING = enum.auto()
    MISSING = enum.auto()
    CANCELED = enum.auto()
    RED = enum.auto()
