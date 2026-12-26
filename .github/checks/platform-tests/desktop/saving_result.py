import unittest
from typing import override

from desktop.app_state import save_app_state
from driver.driver_error import DriverError


# The result of tests that start the app without a session. unittest tells it of a failure before the cleanups of the
# test end the apps, so it saves their state then.
class SavingResult(unittest.TextTestResult):
    # Saves the state and notes the failed check.
    @override
    def addFailure(self, test, err) -> None:
        self._save()
        super().addFailure(test, err)

    # Saves the state and notes the error.
    @override
    def addError(self, test, err) -> None:
        self._save()
        super().addError(test, err)

    # Prints the names of the files with the state, or why it has none.
    def _save(self) -> None:
        try:
            saved = save_app_state()
        except DriverError as error:
            saved = f"None, because {error}."

        print(f"Files with the state of the app:\n{saved}", flush=True)