from driver.driver_error import DriverError


# A failed call that can succeed a moment later, such as a question that a busy app left without an answer. A wait and
# a hold go on after it.
class TransientError(DriverError):
    pass
