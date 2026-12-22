from driver.driver_error import DriverError


# A call of a COM method or function that reported a failure or gave no object where one was needed.
class ComError(DriverError):
    pass
