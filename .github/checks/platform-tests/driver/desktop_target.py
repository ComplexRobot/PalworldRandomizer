from dataclasses import dataclass

from driver.desktop_app import DesktopApp
from driver.target import Target


# One system's driver for the published desktop app, whose process is of the type App.
@dataclass(frozen=True)
class DesktopTarget[App: DesktopApp](Target):
    app: App
