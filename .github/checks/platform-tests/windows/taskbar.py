from driver.control import Control
from driver.role import Role
from driver.step_failure import StepFailure
from windows import win32
from windows.windows_control_reader import WindowsControlReader

TASKBAR_CLASS = "Shell_TrayWnd"


# The button of the taskbar for the open windows of the app with the title. The system starts the button's name with the
# title. Fails the step unless exactly one button has such a name.
def taskbar_button(title: str) -> Control:
    bars = [handle for handle in win32.top_level_windows() if win32.window_class(handle) == TASKBAR_CLASS]
    shown = [control for bar in bars for control in WindowsControlReader(lambda: bar).read_controls().walk()
        if control.role is Role.BUTTON]
    buttons = [button for button in shown if button.name.startswith(title)]

    if len(buttons) != 1:
        raise StepFailure("find the app in the taskbar", f"one button whose name starts with {title!r}",
            f"{[button.name for button in shown]}")

    return buttons[0]
