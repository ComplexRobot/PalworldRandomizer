from driver.driver_error import DriverError


# A read of the app window's controls that met a control that left the window during the read.
class ControlLeftError(DriverError):
    pass
