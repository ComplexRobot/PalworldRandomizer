from driver.driver_error import DriverError


# The system refused a driver a permission it needs, such as the Mac's Accessibility or Screen Recording permission.
class PermissionRefused(DriverError):
    # Names the refused permission in the message.
    def __init__(self, permission: str) -> None:
        super().__init__(f"the system refused the permission {permission}")
