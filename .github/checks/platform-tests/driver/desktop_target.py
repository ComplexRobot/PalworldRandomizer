from dataclasses import dataclass

from driver.desktop_app import DesktopApp
from driver.target import Target


# One system's driver for the published desktop app.
@dataclass(frozen=True)
class DesktopTarget(Target):
    app: DesktopApp
