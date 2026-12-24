from enum import Enum


# A button of the app window that minimizes, maximizes and restores, or closes it, by the name the driver gives it
# from the system's own identity of the button, as ControlReader requires, whoever draws it. Maximize is the Mac's zoom
# button, and WINDOW_BUTTON_NAMES holds the other name of the one that the app draws.
class WindowButton(Enum):
    MINIMIZE = "Minimize"
    MAXIMIZE = "Maximize"
    CLOSE = "Close"


# The name of the maximize button that the app draws while the window is maximized.
RESTORE = "Restore"

# The window button of each name that a driver reads.
WINDOW_BUTTON_NAMES = {**{button.value: button for button in WindowButton}, RESTORE: WindowButton.MAXIMIZE}
