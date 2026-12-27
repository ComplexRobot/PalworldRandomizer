from driver.app_data import CLOSE_MESSAGE
from driver.control import Control

# The title and the text of the toast about a .NET whose files did not load, and of the one about a .NET that has not
# started for a minute.
MISSING_TITLE = "A part of the app did not start"
NOT_LOADED_TOAST = [MISSING_TITLE,
    "A file for the work on the game files did not load. Check the connection and reload the page."]
LATE_TOAST = ["A part of the app has not started yet",
    "To work on the game files, open the app in a new browser tab. On a slow connection, first wait longer."]


# The title and the text of each toast that the page shows, from the top: the last two names before its close button.
def page_toasts(page: Control) -> list[list[str]]:
    toasts: list[list[str]] = []
    names: list[str] = []

    for control in page.walk():
        if control.name == CLOSE_MESSAGE:
            toasts.append(names[-2:])
            names = []
        elif control.name and control.name not in names[-1:]:
            names.append(control.name)

    return toasts
