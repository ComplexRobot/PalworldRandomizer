from dataclasses import dataclass

from cases.browser import Browser
from cases.operating_system import OperatingSystem


# What a target is: the system it runs on and, for the browser build, the browser, which together decide which cases
# apply and which keys the app takes. Name is how the target's output names it, such as "Firefox on Linux X11".
@dataclass(frozen=True)
class TargetProfile:
    name: str
    operating_system: OperatingSystem
    browser: Browser | None

    # Whether the target runs the desktop app rather than the browser build.
    @property
    def is_desktop(self) -> bool:
        return self.browser is None
