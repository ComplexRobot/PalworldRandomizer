from driver.transient_error import TransientError


# A read of the app window's controls that met a control that left the window during the read.
class ControlLeftError(TransientError):
    pass
