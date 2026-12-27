from collections.abc import Mapping

from browsers.browser_launcher import BrowserLauncher
from browsers.tabbed_browser_launcher import TabbedBrowserLauncher

# The size of the window. Chrome 157 to 159 open no dialog for files in one that is less than 400 pixels wide.
WIDTH = 380
HEIGHT = 780


# Starts Chrome with the address alone in a small window without tabs, in which no key can leave the page.
class SmallWindowLauncher(BrowserLauncher):
    # Opens the window through the launcher of the browser with tabs.
    def __init__(self, browser: TabbedBrowserLauncher) -> None:
        self._browser = browser

    # BrowserLauncher: opens the address in the small window.
    def open(self, address: str) -> None:
        self._browser.open_alone(address, WIDTH, HEIGHT)

    # BrowserLauncher: whether the browser still runs.
    def is_running(self) -> bool:
        return self._browser.is_running()

    # BrowserLauncher: the output and the logs of the browser.
    def logs(self) -> Mapping[str, str]:
        return self._browser.logs()

    # BrowserLauncher: closes the window.
    def close(self) -> None:
        self._browser.close()
