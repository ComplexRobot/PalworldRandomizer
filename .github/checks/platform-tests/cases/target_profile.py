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
    # The version of the browser, such as "159.0.7812.60", and None without a browser.
    browser_version: str | None = None

    # Refuses a browser without its version and a version without a browser.
    def __post_init__(self) -> None:
        if (self.browser is None) != (not self.browser_version):
            raise ValueError(f"{self.name} needs a browser version exactly when it has a browser.")

    # Whether the target runs the desktop app rather than the browser build.
    @property
    def is_desktop(self) -> bool:
        return self.browser is None

    # Whether WebKit draws the page of the target: in Safari, and in the desktop app on every system but Windows.
    @property
    def runs_webkit(self) -> bool:
        return self.browser is Browser.SAFARI or (self.is_desktop
            and self.operating_system is not OperatingSystem.WINDOWS)

    # Whether the page of the target takes the orders of the tests, which that of the desktop app does not.
    @property
    def takes_page_orders(self) -> bool:
        return not self.is_desktop

    # The browser with its version and its system, such as "Chrome 159.0.7812.60 on Windows". Fails with ValueError for
    # the desktop app.
    @property
    def browser_text(self) -> str:
        if self.browser is None:
            raise ValueError(f"{self.name} has no browser.")

        return f"{self.browser.value} {self.browser_version} on {self.operating_system.value}"
