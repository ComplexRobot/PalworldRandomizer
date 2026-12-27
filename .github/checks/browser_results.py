# The results of the checks of the browser app: each check by name with whether it passed and what it found.
from browser_page import STATE_SECONDS


# The checks so far.
class Results:
    # Starts without a failed check.
    def __init__(self):
        self._failed = []

    # The name of each failed check so far.
    @property
    def failed(self):
        return tuple(self._failed)

    # Prints the check under the name with what it found, and keeps the name when it did not pass.
    def check(self, name, passed, found):
        if passed:
            print(f"Passed: {name}: {found}")
        else:
            print(f"::error::{name}: {found}")
            self._failed.append(name)

    # Checks under the name that the expression gives the value in the page within the seconds.
    def check_value(self, page, name, expression, value, seconds=STATE_SECONDS):
        reached = page.waits_for(expression, value, seconds)
        self.check(name, reached, f"the page gives {page.described(expression)}, expected {value}")
