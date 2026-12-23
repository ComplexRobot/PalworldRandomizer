# The kinds of the entries in the log of a head.
import enum


# What an entry says: a Mac has the head, all Mac tests passed, one failed, the head lacks something without which no
# Mac can test it, the Mac or GitHub failed before a result was there, or the head is free for another test, because
# its test was stopped or because something asked for a new one. ENDED stands in the log of a job, which gets no further
# head.
class Kind(enum.Enum):
    TAKEN = "taken"
    PASSED = "passed"
    FAILED = "failed"
    INCOMPLETE = "incomplete"
    FAULT = "fault"
    FREED = "freed"
    ENDED = "ended"