from case_fakes.fault import Fault
from case_fakes.focus_place import FocusPlace
from case_fakes.region import Region
from case_fakes.region_kind import RegionKind
from case_fakes.simulated_parts import SimulatedParts
from case_fakes.simulated_tab import SimulatedTab
from case_fakes.simulated_undo_item import SimulatedUndoItem
from cases.operating_system import OperatingSystem
from driver.mouse_button import MouseButton


# What a click does on each region of the simulated app's window.
class SimulatedClicks:
    # Acts on the parts of the app. The system decides whether a middle click pastes.
    def __init__(self, parts: SimulatedParts, system: OperatingSystem, faults: frozenset[Fault]) -> None:
        self._parts = parts
        self._system = system
        self._faults = faults

    # Acts on one click of the button on the region.
    def click(self, button: MouseButton, region: Region) -> None:
        if not self._bring_into_use(region):
            return

        if button == MouseButton.MIDDLE:
            self._middle_click(region)
        else:
            self._left_click(region)

    # Selects the clicked tab, unless the matching fault leaves the selection.
    def click_tab(self, tab: SimulatedTab) -> None:
        if Fault.CLICK_SELECTS_NOTHING not in self._faults:
            self._parts.focus.select(tab)

    # Brings the page into use when the region is a part of a page. A click beside every control of the page takes
    # the focus away. Returns False when the matching fault keeps the click from the page.
    def _bring_into_use(self, region: Region) -> bool:
        focus, tab = self._parts.focus, region.page_tab

        if tab is None:
            return True

        if tab is not focus.selected:
            if Fault.CLICK_IN_A_PAGE_LEAVES_THE_OTHER_IN_USE in self._faults:
                return False

            focus.select(tab)

        if region.kind == RegionKind.PAGE:
            focus.give(None)

        return True

    # Acts on a middle click on the region: it closes a tab, and on Linux it pastes the marked text into the search box.
    def _middle_click(self, region: Region) -> None:
        parts = self._parts

        match region.kind, region.item:
            case RegionKind.TAB, SimulatedTab() as tab:
                parts.tabs.close(tab, Fault.MIDDLE_CLICK_LEAVES_NO_UNDO_ITEM in self._faults)

                if Fault.UNCAUGHT_ERROR_ON_A_MIDDLE_CLICK in self._faults:
                    parts.process.report("NullReferenceException in the strip")

                if Fault.MIDDLE_CLICK_PASTES_THE_MARKED_TEXT in self._faults:
                    parts.typing.paste_marked_text()
            case RegionKind.SEARCH_BOX, _ if self._system == OperatingSystem.LINUX:
                parts.focus.give_to_search_box()
                parts.typing.paste_marked_text()

    # Acts on a left click on the region.
    def _left_click(self, region: Region) -> None:
        parts = self._parts

        match region.kind, region.item:
            case RegionKind.CLOSE_BUTTON, SimulatedTab() as tab:
                if Fault.CLOSE_BUTTON_DOES_NOTHING not in self._faults:
                    parts.tabs.close(tab)
            case RegionKind.TAB, SimulatedTab() as tab:
                self.click_tab(tab)
            case RegionKind.MENU_ROW, SimulatedTab() as tab:
                parts.menu.pick(region.name, tab)
            case RegionKind.UNDO_ITEM, SimulatedUndoItem() as undo_item:
                parts.tabs.restore(undo_item)
            case RegionKind.PLUS, _:
                parts.tabs.click_plus()
            case RegionKind.SEARCH_BOX, _:
                parts.focus.give_to_search_box()
            case RegionKind.CONTENTS, _:
                parts.focus.give(FocusPlace.CONTENTS)
            case RegionKind.PAGE_BUTTON, SimulatedTab() as tab:
                parts.focus.give(None)
                tab.open_panel_page()
            case RegionKind.PANEL_BUTTON, _:
                parts.panel_button.click()
            case RegionKind.SETTINGS_BUTTON, _:
                parts.tabs.add(True, shows_settings=True)
            case RegionKind.CATEGORY, SimulatedTab() as tab:
                if Fault.CATEGORY_OPENS_NOTHING not in self._faults:
                    tab.categories.open(region.name)

                if Fault.CATEGORY_FROM_THE_LIST_LOSES_ITS_PLACE in self._faults:
                    tab.scroll_settings_to_start()
            case RegionKind.HISTORY_BUTTON, SimulatedTab() as tab:
                tab.categories.click(region.name, self._faults)

                if Fault.BACK_LOSES_THE_PLACE_OF_THE_CATEGORY in self._faults:
                    tab.scroll_settings_to_start()
            case RegionKind.LANGUAGE_DROPDOWN, _:
                parts.languages.open_dropdown()
            case RegionKind.DATE_DROPDOWN, _:
                parts.dates.open_dropdown(region.name)
            case RegionKind.LANGUAGE_BUTTON, _:
                parts.focus.give(None)
                parts.languages.open()
            case RegionKind.LANGUAGE_ROW, _ if region.language is not None:
                parts.languages.choose_in_list(region.language)
