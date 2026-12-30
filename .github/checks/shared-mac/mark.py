# What the status Checks on macOS says about the Mac tests of a head beyond GitHub's state.
import enum


# No Mac had the head, a Mac tests it, all its Mac tests passed, one failed, it lacks something without which no Mac can
# test it, or a Mac had it and gave no result.
class Mark(enum.Enum):
    WAITING = ""
    TESTING = "testing"
    PASSED = "passed"
    FAILED = "failed"
    INCOMPLETE = "incomplete"
    LOST = "lost"