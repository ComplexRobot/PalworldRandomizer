# Why restart_jobs.py starts a job again.
import enum


# The reason, with the words that name it in the log.
class RestartReason(enum.Enum):
    NO_MACHINE = "got no machine"
    LOST_MACHINE = "lost its machine"
    NO_TEST = "ended before its first test"
    NO_UPLOAD = "failed only at an upload"
