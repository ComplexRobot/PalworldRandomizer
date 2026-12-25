from cases.case_context import STEP_LIMIT_SECONDS
from driver.launched_desktop_app import START_SECONDS

__all__ = ["START_SECONDS", "WAIT_SECONDS"]

# The seconds in which the app has to show a reaction, as in the shared cases. START_SECONDS are those of its start
# until its whole UI shows, the same ones that the driver gives a start.
WAIT_SECONDS = STEP_LIMIT_SECONDS

# The least width and height that the app gives its window.
LEAST_SIZE = (480, 360)
