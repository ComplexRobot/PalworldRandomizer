from driver.transient_error import TransientError


# The app gave no answer to an accessibility call, as while it starts and before it serves its accessibility
# interface, or while it is too busy to answer within the messaging timeout.
class NoAnswer(TransientError):
    pass
