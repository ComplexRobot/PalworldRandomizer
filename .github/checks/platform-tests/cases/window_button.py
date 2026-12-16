from enum import Enum


# A button of the app window that minimizes, maximizes and restores, or closes it, by the name the driver gives it
# from the system's own identity of the button, as ControlReader requires, whoever draws it. Maximize is the Mac's zoom
# button.
class WindowButton(Enum):
    MINIMIZE = "Minimize"
    MAXIMIZE = "Maximize"
    CLOSE = "Close"
