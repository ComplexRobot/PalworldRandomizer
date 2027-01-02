from abc import abstractmethod

from driver.app_process import AppProcess


# The published desktop app as a process whose minimized window the system shows again. A driver implements it once per
# system.
class DesktopApp(AppProcess):
    # Starts the app without waiting for its window, which start also waits for.
    @abstractmethod
    def launch(self) -> None:
        pass

    # Asks the system to show the minimized window again, in front of the windows of other apps, as a click on the app
    # in the taskbar or the Dock does.
    @abstractmethod
    def restore(self) -> None:
        pass
