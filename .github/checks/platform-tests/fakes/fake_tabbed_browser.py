from collections.abc import Mapping
from dataclasses import replace

from browsers.browser_processes import BrowserProcesses
from driver.control import Control
from driver.control_reader import ControlReader
from driver.key import Key
from driver.rectangle import Rectangle
from driver.role import Role
from fakes.controls import button, content, tab
from fakes.fake_input_device import FakeInputDevice


# A browser whose window shows its tabs, a toolbar and a page that holds a tab of its own. Each address opens as the
# last tab with the page's title from titles, or the address, as its name. The press of W closes the selected tab.
class FakeTabbedBrowser(FakeInputDevice, BrowserProcesses, ControlReader):
    # Notes in the events and shows no tab.
    def __init__(self, events: list[str]) -> None:
        super().__init__(events)
        self.titles: dict[str, str] = {}
        self.names: list[str] = []
        self.closed: list[str] = []
        self.selects_new_tabs = True
        self.running = False

    # BrowserProcesses: runs and shows the address in its one tab.
    def start(self, address: str) -> None:
        self.running = True
        self.names = [address]

    # BrowserProcesses: shows the address in a new last tab.
    def open_tab(self, address: str) -> None:
        self.names.append(self.titles.get(address, address))

    # BrowserProcesses: whether the browser runs.
    def is_running(self) -> bool:
        return self.running

    # BrowserProcesses: one line of output.
    def logs(self) -> Mapping[str, str]:
        return {"browser": "opened"}

    # BrowserProcesses: stops running.
    def stop(self) -> None:
        self.running = False

    # InputDevice: notes the press, and closes the selected last tab for W.
    def press_key(self, key: Key | str) -> None:
        super().press_key(key)

        if key == "w":
            self.closed.append(self.names.pop())

    # ControlReader: the window with the tabs, of which the last or, without selects_new_tabs, the first is selected.
    def read_controls(self) -> Control:
        selected = len(self.names) - 1 if self.selects_new_tabs else 0
        tabs = [tab(name, index == selected) for index, name in enumerate(self.names)]
        strip = Control(Role.TAB_LIST, "", Rectangle(0, 0, 900, 40), "", None, False, False, tuple(tabs))
        window = content(strip, button("Reload"), content(tab("a tab of the page", True)))
        return replace(window, role=Role.OTHER)
