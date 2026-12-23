# The kinds of the entries in the log of a head.
import enum


# What an entry says: a job took the head, all Mac tests passed, one failed, the head contains one that failed, or the
# head is free for another test, because its job left it without a result or because a person asked for that.
class Kind(enum.Enum):
    TAKEN = "taken"
    PASSED = "passed"
    FAILED = "failed"
    CONTAINS_FAILED = "contains-failed"
    FREED = "freed"
