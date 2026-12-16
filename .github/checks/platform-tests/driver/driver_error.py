# A platform call of a driver that failed. Every service of a driver raises it, or a subclass, for each failed call.
class DriverError(Exception):
    pass
