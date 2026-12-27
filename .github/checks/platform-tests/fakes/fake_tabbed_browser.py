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


# A browser whose window shows its tabs, a toolbar and a page that holds a tab of its own. Each address opens as a tab
# with the page's title from titles, or the address, as its name. The press of 9 selects the last tab, except for as
# many first ones as lost_selections counts. The press of W closes the selected tab and selects its neighbor, the next
# one if any.
class FakeTabbedBrowser(FakeInputDevice, BrowserProcesses, ControlReader):
    # Notes in the events and shows no tab.
    def __init__(self, events: list[str]) -> None:
        super().__init__(events)
        self.titles: dict[str, str] = {}
        self.names: list[str] = []
        self.closed: list[str] = []
        self.selected = 0
        self.opened_tab = 0
        self.lost_selections: float = 0
        self.running = False

    # BrowserProcesses: runs and shows a tab for each address, the one at the index opened_tab selected.
    def start(self, *addresses: str) -> None:
        self.running = True
        self.names = [self.titles.get(address, address) for address in addresses]
        self.selected = self.opened_tab

    # BrowserProcesses: whether the browser runs.
    def is_running(self) -> bool:
        return self.running

    # BrowserProcesses: one line of output.
    def logs(self) -> Mapping[str, str]:
        return {"browser": "opened"}

    # BrowserProcesses: stops running.
    def stop(self) -> None:
        self.running = False

    # InputDevice: notes the press, selects the last tab for 9 unless the browser loses it, and closes the selected tab
    # for W.
    def press_key(self, key: Key | str) -> None:
        super().press_key(key)

        if key == "9":
            if self.lost_selections > 0:
                self.lost_selections -= 1
            else:
                self.selected = len(self.names) - 1

        if key == "w":
            self.closed.append(self.names.pop(self.selected))
            self.selected = min(self.selected, len(self.names) - 1)

    # ControlReader: the window with the tabs.
    def read_controls(self) -> Control:
        tabs = [tab(name, index == self.selected) for index, name in enumerate(self.names)]
        strip = Control(Role.TAB_LIST, "", Rectangle(0, 0, 900, 40), children=tuple(tabs))
        window = content(strip, button("Reload"), content(tab("a tab of the page", True)))
        return replace(window, role=Role.OTHER)
