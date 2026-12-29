# Tests that each case fails on the simulated app with the fault planted that breaks the behavior it covers, and that
# its failure names the step, the expected state and the state last read.
import unittest
from dataclasses import replace

from case_fakes.fault import Fault
from case_fakes.profiles import (CHROME_ON_LINUX, CHROME_ON_WINDOWS, FIREFOX_ON_LINUX, FIREFOX_ON_WINDOWS,
    LINUX_DESKTOP, MAC_DESKTOP, SAFARI_ON_MAC, WINDOWS_DESKTOP)
from case_fakes.simulated_target import SimulatedTarget
from cases.border_cases import PANEL_BORDER_CASE_NAME
from cases.category_cases import (CATEGORIES_CASE_NAME, DOCKED_HISTORY_CASE_NAME, HISTORY_KEYS_CASE_NAME,
    REOPENED_CASE_NAME)
from cases.contents_state import ContentsState
from cases.contents_steps import CONTENTS, SELECTED_WORD, TYPED_WORDS
from cases.date_cases import DATE_CASE_NAME
from cases.docking_cases import DOCKED_CONTENTS_CASE_NAME, DOCKING_CASE_NAME
from cases.docking_keys_cases import KEYBOARD_CASE_NAME
from cases.drag_cases import DRAG_CASE_NAME, DRAGGED_CONTENTS_CASE_NAME
from cases.drop_cases import DROP_CASE_NAME
from cases.language_cases import LANGUAGE_DROPDOWN_CASE_NAME, LANGUAGE_LIST_CASE_NAME
from cases.new_tab_page import NEW_TAB
from cases.page_border_cases import BORDER_CONTENTS_CASE_NAME, PAGE_BORDER_CASE_NAME
from cases.page_cases import KEPT_CONTENTS_CASE_NAME
from cases.panel_cases import HIDDEN_PANEL_CASE_NAME
from cases.panel_move_cases import MOVED_CONTENTS_CASE_NAME, PANEL_DRAG_CASE_NAME
from cases.randomizer_cases import CONTROLS_CASE_NAME, DESCRIPTION_CASE_NAME, SAVING_CASE_NAME
from cases.scroll_cases import GROWN_BOX_CASE_NAME
from cases.warning_cases import WARNING_CASE_NAME
from driver.step_failure import StepFailure

# The state of the contents of a page after a case used them, as they stay without a fault.
USED_CONTENTS = ContentsState(shown=True, text=TYPED_WORDS, selected=SELECTED_WORD, right=0, down=300, focused=CONTENTS)


# How a message tells USED_CONTENTS with the values that a fault changes.
def used_contents(**changes: str | int) -> str:
    return repr(replace(USED_CONTENTS, **changes))


# Each planted fault, a target it is planted on, the case that must fail and a part of the failure's message.
PLANTED = (
    (Fault.PLUS_ADDS_A_LATE_SECOND_TAB, WINDOWS_DESKTOP, "The plus adds one selected tab",
        "click the plus: expected 2 tabs, the last selected for 1.0 seconds; last observed tab, tab*, tab, plus"),
    (Fault.PLUS_LEAVES_THE_SELECTION, CHROME_ON_WINDOWS, "The plus adds one selected tab",
        "click the plus: expected 2 tabs, the last selected with an empty search box within 10.0 seconds; "
        "last observed tab*, tab, plus"),
    (Fault.CLICK_SELECTS_NOTHING, WINDOWS_DESKTOP, "Dragging a tab reorders the tabs",
        "click tab 1: expected tab 1 selected within 10.0 seconds"),
    (Fault.MIDDLE_CLICK_LEAVES_NO_UNDO_ITEM, MAC_DESKTOP,
        "A middle click closes a tab into an Undo item, which brings it back",
        "middle-click tab 2: expected an Undo item in the place of tab 2 within"),
    (Fault.CLOSE_BUTTON_DOES_NOTHING, LINUX_DESKTOP, "The X of a tab closes it into an Undo item",
        "click the X of tab 2: expected an Undo item in the place of tab 2 within"),
    (Fault.MAC_TAKES_A_CONTROL_CLICK_FOR_A_LEFT_CLICK, SAFARI_ON_MAC, "The X of a tab closes it into an Undo item",
        "click the X of tab 2 with Control held: expected the menu of the tab open within"),
    (Fault.MAC_TAKES_A_CONTROL_CLICK_FOR_A_LEFT_CLICK, MAC_DESKTOP, "The X of a tab closes it into an Undo item",
        "click the X of tab 2 with Control held: expected the menu of the tab open within"),
    (Fault.DOUBLE_CLICK_ON_AN_X_HITS_THE_NEXT_TAB, WINDOWS_DESKTOP, "A double-click on the X of a tab closes it alone",
        "double-click the X of tab 1: expected tab 2 selected, its search box holding 'three' within"),
    (Fault.UNDO_BRINGS_BACK_A_NEW_TAB, WINDOWS_DESKTOP,
        "A middle click closes a tab into an Undo item, which brings it back",
        "click the Undo item: expected tab 2 selected, its search box holding 'two' within"),
    (Fault.UNDO_PUTS_THE_TAB_LAST, FIREFOX_ON_LINUX,
        "A middle click closes a tab into an Undo item, which brings it back",
        "click the Undo item: expected tab 2 selected, its search box holding 'two' within"),
    (Fault.DRAG_MOVES_NOTHING, WINDOWS_DESKTOP, "Dragging a tab reorders the tabs",
        "drag tab 1 past the middle of tab 2: expected the dragged tab second within"),
    (Fault.DRAG_OVER_THE_PAGES_LEAVES_THE_TAB_MOVED, LINUX_DESKTOP, DRAG_CASE_NAME,
        "drag tab 1 to the left edge: expected tab*, tab, tab, plus; one* within 10.0 seconds; last observed "
        "'tab, tab*, tab, plus; one*'"),
    (Fault.RELEASE_AT_AN_EDGE_DOCKS_NOTHING, WINDOWS_DESKTOP, DRAG_CASE_NAME,
        "release tab 1 at the left edge: expected tab*, tab, tab, plus; one* | three within 10.0 seconds; "
        "last observed 'tab*, tab, tab, plus; one*'"),
    (Fault.TAB_DOCKS_AT_THE_OTHER_EDGE, SAFARI_ON_MAC, DRAG_CASE_NAME,
        "release tab 1 at the left edge: expected tab*, tab, tab, plus; one* | three within 10.0 seconds; "
        "last observed 'tab*, tab, tab, plus; three | one*'"),
    (Fault.DOCKED_PAGE_LOSES_THE_KEYS, FIREFOX_ON_LINUX, DRAG_CASE_NAME,
        "release tab 1 at the left edge: expected tab*, tab, tab, plus; one* | three within 10.0 seconds; "
        "last observed 'tab*, tab, tab, plus; one | three'"),
    (Fault.RELEASE_OVER_THE_MIDDLE_LEAVES_THE_TAB_DOCKED, CHROME_ON_WINDOWS, DRAG_CASE_NAME,
        "release tab 1 over the middle: expected tab*, tab, tab, plus; one* within 10.0 seconds; last observed "
        "'tab*, tab, tab, plus; one* | three'"),
    (Fault.DOCKED_PAGE_LOSES_THE_SCROLL_POSITION, FIREFOX_ON_WINDOWS, DRAGGED_CONTENTS_CASE_NAME,
        "release tab 1 at the left edge: expected the contents unchanged within 10.0 seconds; "
        f"last observed {used_contents(down=0)}"),
    (Fault.UNDOCKED_PAGE_LOSES_THE_SELECTED_TEXT, CHROME_ON_LINUX, DRAGGED_CONTENTS_CASE_NAME,
        "release tab 1 over the middle: expected the contents unchanged within 10.0 seconds; "
        f"last observed {used_contents(selected="")}"),
    (Fault.MENU_CLOSES_AT_THE_RELEASE, LINUX_DESKTOP, "The menu of a tab moves it",
        "right-click tab 1: expected the menu of the tab open within"),
    (Fault.MENU_MOVES_NOTHING, CHROME_ON_WINDOWS, "The menu of a tab moves it",
        "click tab 1 after the move: expected tab 1 selected, its search box holding 'two' within"),
    (Fault.DOCK_ROW_DOES_NOTHING, WINDOWS_DESKTOP, DOCKING_CASE_NAME,
        "click 'Dock left': expected tab, tab, tab*, plus; one | three* within 10.0 seconds; last observed "
        "'tab, tab, tab*, plus; three*'"),
    (Fault.TAB_DOCKS_AT_THE_TOP, CHROME_ON_LINUX, DOCKING_CASE_NAME,
        "click 'Dock left': expected tab, tab, tab*, plus; one | three* within 10.0 seconds; last observed "
        "'tab, tab, tab*, plus; one / three*'"),
    (Fault.DOCKED_PAGE_LOSES_THE_TYPED_TEXT, FIREFOX_ON_WINDOWS, DOCKING_CASE_NAME,
        "click 'Dock left': expected tab, tab, tab*, plus; one | three* within 10.0 seconds; last observed "
        "'tab, tab, tab*, plus;  | three*'"),
    (Fault.CLICK_IN_A_PAGE_LEAVES_THE_OTHER_IN_USE, SAFARI_ON_MAC, DOCKING_CASE_NAME,
        "click into the page of tab 1: expected tab*, tab, tab, plus; one* | three within"),
    (Fault.UNDOCKED_TAB_STAYS_BEHIND, MAC_DESKTOP, DOCKING_CASE_NAME,
        "click 'Undock': expected tab*, tab, tab, plus; onepal* within"),
    (Fault.DOCKED_PAGE_LOSES_THE_SCROLL_POSITION, CHROME_ON_WINDOWS, DOCKED_CONTENTS_CASE_NAME,
        "click 'Dock left': expected the contents unchanged within 10.0 seconds; "
        f"last observed {used_contents(down=0)}"),
    (Fault.CLOSED_TAB_MOVES_THE_FOCUS, FIREFOX_ON_LINUX, DOCKED_CONTENTS_CASE_NAME,
        "close tab 3: expected the contents unchanged within 10.0 seconds; "
        f"last observed {used_contents(focused="Search")}"),
    (Fault.UNDOCKED_PAGE_LOSES_THE_SELECTED_TEXT, SAFARI_ON_MAC, DOCKED_CONTENTS_CASE_NAME,
        "click 'Undock': expected the contents unchanged within 10.0 seconds; "
        f"last observed {used_contents(selected="")}"),
    (Fault.DOCK_ROW_DOES_NOTHING, CHROME_ON_LINUX, DOCKED_CONTENTS_CASE_NAME,
        "click 'Dock left': expected the pages in the rows (('one', 'three'),) within 10.0 seconds; last observed "
        "{'one': "),
    (Fault.SHORTCUT_GOES_BACK_IN_THE_MIDDLE, SAFARI_ON_MAC, DOCKED_HISTORY_CASE_NAME,
        "press Command+[ in the docked page: expected the category 'Setup' alone within 10.0 seconds; last observed "
        "['Licenses']"),
    (Fault.SHORTCUT_GOES_BACK_IN_THE_MIDDLE, WINDOWS_DESKTOP, DOCKED_HISTORY_CASE_NAME,
        "press Alt+Left in the docked page: expected the category 'Setup' alone within 10.0 seconds; last observed "
        "['Licenses']"),
    (Fault.BORDER_LEAVES_ITS_NEIGHBORS_ALONE, WINDOWS_DESKTOP, PANEL_BORDER_CASE_NAME,
        "drag the border beside the panel: expected the neighbors of the border [272, 520] wide within 10.0 seconds; "
        "last observed no panel 'Categories' that ends at the border"),
    (Fault.BORDER_LEAVES_ITS_NEIGHBORS_ALONE, SAFARI_ON_MAC, PANEL_BORDER_CASE_NAME,
        "drag the border beside the panel: expected the neighbors of the border [272] wide within 10.0 seconds; "
        "last observed no panel 'Categories' that ends at the border"),
    (Fault.SETTINGS_PAGE_HAS_NO_BORDER, FIREFOX_ON_WINDOWS, PANEL_BORDER_CASE_NAME,
        "click the settings button: expected a border beside the panel 'Categories' within 10.0 seconds; "
        "last observed 0"),
    (Fault.MOVED_PANEL_IGNORES_A_DRAG, CHROME_ON_WINDOWS, PANEL_DRAG_CASE_NAME,
        "release the panel at the left side: expected the panel there within"),
    (Fault.DRAG_SURVIVES_A_RELEASE_OVER_ANOTHER_WINDOW, WINDOWS_DESKTOP,
        "A release over another window ends a tab drag",
        "move the pointer across the strip after the release: expected tab, tab*, tab, plus unchanged"),
    (Fault.ANOTHER_WINDOW_COVERS_THE_APP, SAFARI_ON_MAC, "A drop changes nothing but the text of a text box",
        "to Point(left=500.0, top=640): expected the app window and no other one at the place of the drop within 1 "
        "seconds; last observed False"),
    (Fault.TYPING_IGNORES_THE_CARET, MAC_DESKTOP, "Alt+Left and Alt+Right move the caret by a word",
        "type 'x': expected the search box with the keys, holding 'alpha xbeta' with the caret at 7 within"),
    (Fault.WORD_MOVES_BY_ONE_CHARACTER, SAFARI_ON_MAC, "Alt+Left and Alt+Right move the caret by a word",
        "press Alt+Left: expected the search box with the keys, holding 'alpha beta' with the caret at 6 within"),
    (Fault.SHORTCUT_TYPES_ITS_CHARACTER, MAC_DESKTOP,
        "Command+[ and Command+] do nothing while no page has a history",
        "press Command+[: expected tab*, plus; search box 'pal' caret 3 unchanged for 1.0 seconds"),
    (Fault.SHORTCUT_TYPES_ITS_CHARACTER, WINDOWS_DESKTOP, "Control+4 to Control+9 do nothing with 3 tabs",
        "press Control+4: expected tab*, tab, tab, plus; search box 'one' caret 3 unchanged for 1.0 seconds"),
    (Fault.MAC_TAKES_CONTROL_FOR_COMMAND, MAC_DESKTOP, "Control+T does nothing, then Command+T adds a selected tab",
        "press Control+T: expected tab, tab, tab*, plus; search box 'three' caret 5 unchanged for 1.0 seconds"),
    (Fault.NEXT_TAB_STOPS_AT_THE_LAST, WINDOWS_DESKTOP, "The keys bring back a tab and go from tab to tab",
        "press Control+Tab: expected tab 1 selected, its search box holding 'one' within"),
    (Fault.NEXT_AND_PREVIOUS_TAB_ARE_SWAPPED, WINDOWS_DESKTOP, "Control+Tab selects the next tab",
        "press Control+Tab: expected tab 3 selected, its search box holding 'three' within"),
    (Fault.NINTH_DIGIT_SELECTS_THE_LAST_TAB, CHROME_ON_WINDOWS, "Control+4 to Control+9 do nothing with 3 tabs",
        "press Control+9: expected tab*, tab, tab, plus; search box 'one' caret 3 unchanged for 1.0 seconds"),
    (Fault.CLOSE_SELECTS_THE_TAB_TO_THE_LEFT, LINUX_DESKTOP, "Control+W closes the selected tab into an Undo item",
        "press Control+W: expected tab 2 selected, its search box holding 'three' within"),
    (Fault.HISTORY_KEY_MOVES_THE_CARET, WINDOWS_DESKTOP,
        "Alt+Left and Alt+Right do nothing while no page has a history",
        "press Alt+Left: expected tab*, plus; search box 'pal' caret 3 unchanged for 1.0 seconds"),
    (Fault.SHORTCUTS_DO_NOTHING, WINDOWS_DESKTOP, "Control+T adds a selected tab",
        "press Control+T: expected a fourth tab, selected, its search box empty within"),
    (Fault.WRAPPED_TABS_COVER_THE_WINDOW_BUTTONS, WINDOWS_DESKTOP, "The strip leaves the window buttons clear",
        "read the strip with the tabs in two rows: expected no tab, button or text box over a window button within"),
    (Fault.BROWSER_DRAWS_WINDOW_BUTTONS, CHROME_ON_WINDOWS, "The plus adds one selected tab",
        "read the app's controls: expected no window button in the page; last observed Minimize, Maximize, Close"),
    (Fault.UNCAUGHT_ERROR_ON_A_MIDDLE_CLICK, FIREFOX_ON_LINUX,
        "A middle click closes a tab into an Undo item, which brings it back",
        "middle-click tab 2: expected no uncaught error; last observed 1 uncaught errors: NullReferenceException in "
        "the strip"),
    (Fault.EXITS_ON_A_NEW_TAB_KEY, MAC_DESKTOP, "Control+T does nothing, then Command+T adds a selected tab",
        "press Command+T: expected the app still running; last observed the app exited"),
    (Fault.SHORTCUTS_DO_NOTHING, SAFARI_ON_MAC,
        "Control+Shift+T does nothing, then Command+Shift+T brings back the tab closed last",
        "press Command+Shift+T: expected tab 2 back in its place"),
    (Fault.SHORTCUTS_DO_NOTHING, FIREFOX_ON_WINDOWS, "Control+1 to Control+3 select their tabs",
        "press Control+2: expected tab 2 selected, its search box holding 'two' within"),
    (Fault.SHORTCUTS_KEEP_THEIR_DEFAULT, CHROME_ON_WINDOWS, "Control+4 to Control+9 do nothing with 3 tabs",
        "press Control+4: expected the page to cancel the key, so that the browser leaves it alone; last observed "
        "Control+4 delivered to the page and handled by the browser as well with 2 browser tabs, 1 closed"),
    (Fault.MARKED_TEXT_CANNOT_BE_PASTED, LINUX_DESKTOP, "A middle click on the selected tab pastes nothing",
        "middle-click the search box: expected the search box with the keys, holding 'palpal' with the caret at 6 "
        "within"),
    (Fault.MIDDLE_CLICK_PASTES_THE_MARKED_TEXT, CHROME_ON_LINUX, "A middle click on the selected tab pastes nothing",
        "middle-click tab 2: expected tab 1 selected, its search box holding '' within"),
    (Fault.START_LEAVES_THE_KEYS_OUTSIDE, CHROME_ON_WINDOWS, "Typed text goes into the search box without a click",
        "start the app: expected the search box with the keys, holding '' with the caret at 0 within"),
    (Fault.SHOWN_TAB_LEAVES_THE_KEYS_OUTSIDE, SAFARI_ON_MAC, "Typed text goes into the search box without a click",
        "add a tab: expected the search box with the keys, holding '' with the caret at 0 within"),
    (Fault.DROPPED_ADDRESS_REPLACES_THE_APP, CHROME_ON_WINDOWS, DROP_CASE_NAME,
        "drop a file on the page: expected one tab, its search box holding '' within"),
    (Fault.DROPPED_ADDRESS_GOES_INTO_THE_SEARCH_BOX, FIREFOX_ON_LINUX, DROP_CASE_NAME,
        "drop a file on the search box: expected one tab, its search box holding '' within"),
    (Fault.SEARCH_BOX_REFUSES_A_DROPPED_TEXT, SAFARI_ON_MAC, DROP_CASE_NAME,
        "drop a text on the search box: expected one tab, its search box holding 'pal' within"),
    (Fault.HOST_LEAVES_A_DROPPED_TEXT_TO_THE_PAGE, WINDOWS_DESKTOP, DROP_CASE_NAME,
        "drop a text on the search box: expected one tab, its search box holding '' "),
    (Fault.SHIFT_TAB_LEAVES_THE_LANGUAGE_LIST, CHROME_ON_LINUX, LANGUAGE_LIST_CASE_NAME,
        "press Shift+Tab: expected a row under the first with the keys within"),
    (Fault.RELOAD_FORGETS_THE_LANGUAGE, SAFARI_ON_MAC, LANGUAGE_LIST_CASE_NAME,
        "open the language list: expected the check mark at 'Deutsch' within"),
    (Fault.DROPDOWN_STAYS_SHUT, CHROME_ON_LINUX, LANGUAGE_DROPDOWN_CASE_NAME,
        "click the dropdown 'Language': expected the list of the dropdown 'Language' open within 10.0 seconds; last "
        "observed False"),
    (Fault.DROPDOWN_STAYS_OPEN, CHROME_ON_WINDOWS, LANGUAGE_DROPDOWN_CASE_NAME,
        "choose 'Deutsch' in the dropdown: expected the list of the dropdown 'Language' closed within 10.0 seconds; "
        "last observed True"),
    (Fault.DROPDOWN_CHOOSES_NOTHING, WINDOWS_DESKTOP, LANGUAGE_DROPDOWN_CASE_NAME,
        "choose 'Deutsch' in the dropdown: expected the dropdown 'Language' with 'Deutsch' within"),
    (Fault.DROPDOWN_CHANGES_AT_THE_CLICK, FIREFOX_ON_WINDOWS, LANGUAGE_DROPDOWN_CASE_NAME,
        "click the dropdown 'Language': expected 'English' still chosen for 1.0 seconds; last observed 'Italiano'"),
    (Fault.LANGUAGE_LIST_IGNORES_THE_DROPDOWN, SAFARI_ON_MAC, LANGUAGE_DROPDOWN_CASE_NAME,
        "open the language list: expected the check mark at 'Deutsch' within"),
    (Fault.DROPDOWN_IGNORES_THE_LANGUAGE_LIST, LINUX_DESKTOP, LANGUAGE_DROPDOWN_CASE_NAME,
        "choose 'English' in the language list: expected the dropdown 'Language' with 'English' within"),
    (Fault.POINTER_OPENS_NO_MESSAGE, WINDOWS_DESKTOP, WARNING_CASE_NAME,
        "within 10.0 seconds; last observed the window without a change"),
    (Fault.MESSAGE_CLOSES_AT_REST, MAC_DESKTOP, WARNING_CASE_NAME,
        "rest the pointer on the icon of the warning: expected the message at Rectangle("),
    (Fault.MESSAGE_MOVES_AT_REST, FIREFOX_ON_LINUX, WARNING_CASE_NAME,
        "no edge more than 1 pixel away for 1.0 seconds; last observed Rectangle("),
    (Fault.PAGE_CUTS_OFF_THE_MESSAGE, CHROME_ON_LINUX, WARNING_CASE_NAME,
        "within 10.0 seconds; last observed a box without a border on each side at"),
    (Fault.WINDOW_CUTS_OFF_THE_MESSAGE, CHROME_ON_WINDOWS, WARNING_CASE_NAME,
        "within 10.0 seconds; last observed a box that the end of the window cuts off at"),
    (Fault.BOX_CUTS_OFF_THE_MESSAGE, FIREFOX_ON_WINDOWS, WARNING_CASE_NAME,
        "within 10.0 seconds; last observed a text that touches a side of the box at"),
    (Fault.WHEEL_LEAVES_THE_SETTINGS_PAGE, CHROME_ON_WINDOWS, DATE_CASE_NAME,
        "scroll to the dropdown 'Order of day, month and year': expected the whole dropdown inside "
        "Rectangle(left=100, top=160, width=800, height=510), or further up than before within 10.0 seconds; "
        "last observed Rectangle(left=400, top=720, width=200, height=30)"),
    (Fault.SETTINGS_PAGE_OPENS_SCROLLED_DOWN, SAFARI_ON_MAC, DATE_CASE_NAME,
        "scroll to the dropdown 'Order of day, month and year': expected the whole dropdown inside "
        "Rectangle(left=100, top=160, width=800, height=510); last observed Rectangle(left=400, top=120, width=200, "
        "height=30)"),
    (Fault.DATE_EXAMPLE_IGNORES_THE_ORDER, WINDOWS_DESKTOP, DATE_CASE_NAME,
        "choose 'Day, month, year': expected the text box 'Example' with '31/12/2026 5:08 PM' within"),
    (Fault.DATE_EXAMPLE_IGNORES_THE_SEPARATOR, CHROME_ON_LINUX, DATE_CASE_NAME,
        "choose 'Hyphen (-)': expected the text box 'Example' with '31-12-2026 5:08 PM' within"),
    (Fault.DATE_EXAMPLE_IGNORES_THE_CLOCK, MAC_DESKTOP, DATE_CASE_NAME,
        "choose '24 hours': expected the text box 'Example' with '31-12-2026 17:08' within"),
    (Fault.BAD_DATE_FORMAT_HAS_NO_WARNING, SAFARI_ON_MAC, DATE_CASE_NAME,
        "type 'HH:mm' and press Enter: expected one button 'Not every system allows the character : in a file name."),
    (Fault.BAD_DATE_FORMAT_NAMES_THE_FILES, FIREFOX_ON_LINUX, DATE_CASE_NAME,
        "type 'HH:mm' and press Enter: expected the text box 'Example of a file name' with '2026-12-31-17-08-09.csv' "
        "within"),
    (Fault.RELOAD_FORGETS_THE_DATE_ORDER, CHROME_ON_WINDOWS, DATE_CASE_NAME,
        "click the settings button: expected the dropdown 'Order of day, month and year' with 'Day, month, year' "
        "within"),
    (Fault.RELOAD_KEEPS_A_BAD_DATE_FORMAT, LINUX_DESKTOP, DATE_CASE_NAME,
        "open Setup again: expected the text box 'Date format for file names' with 'yyyy-MM-dd-HH-mm-ss' within"),
    (Fault.RELOAD_FORGETS_THE_DATE_SEPARATOR, FIREFOX_ON_WINDOWS, DATE_CASE_NAME,
        "open Setup again: expected the separator 'Hyphen (-)' and the clock '24 hours' within 10.0 seconds; last "
        "observed ('Slash (/)', '24 hours')"),
    (Fault.RELOAD_FORGETS_THE_CLOCK, SAFARI_ON_MAC, DATE_CASE_NAME,
        "open Setup again: expected the separator 'Hyphen (-)' and the clock '24 hours' within 10.0 seconds; last "
        "observed ('Hyphen (-)', 'Same as language')"),
    (Fault.RETURN_TO_THE_LANGUAGE_CHANGES_NOTHING, WINDOWS_DESKTOP, DATE_CASE_NAME,
        "choose 'Same as language' in the dropdown: expected the dropdown 'Clock' with 'Same as language' within"),
    (Fault.STRIP_END_FOLLOWS_WRAPPED_TABS, FIREFOX_ON_WINDOWS,
        "Wrapped tabs leave the language and the settings button at the end of the first row",
        "read the strip with the tabs in two rows: expected the first row ending with the language button and the "
        "settings button within"),
    (Fault.SHOWN_PAGE_LOSES_THE_TYPED_TEXT, CHROME_ON_WINDOWS, KEPT_CONTENTS_CASE_NAME,
        f"last observed {used_contents(text="", selected="")}"),
    (Fault.SHOWN_PAGE_LOSES_THE_SELECTED_TEXT, FIREFOX_ON_LINUX, KEPT_CONTENTS_CASE_NAME,
        f"last observed {used_contents(selected="")}"),
    (Fault.SHOWN_PAGE_LOSES_THE_SCROLL_POSITION, SAFARI_ON_MAC, KEPT_CONTENTS_CASE_NAME,
        f"last observed {used_contents(down=0)}"),
    (Fault.SHOWN_PAGE_LOSES_THE_FOCUS, CHROME_ON_LINUX, KEPT_CONTENTS_CASE_NAME,
        f"last observed {used_contents(focused="Search")}"),
    (Fault.PANEL_DRAG_MOVES_NOTHING, FIREFOX_ON_WINDOWS, PANEL_DRAG_CASE_NAME,
        "release the panel at the right side: expected the panel there within"),
    (Fault.ESCAPE_LEAVES_THE_DRAG_OF_A_PANEL, SAFARI_ON_MAC, PANEL_DRAG_CASE_NAME,
        "press Escape during a drag to the left side: expected the panel at the right side for"),
    (Fault.MOVED_PANEL_LOSES_THE_SCROLL_POSITION, SAFARI_ON_MAC, MOVED_CONTENTS_CASE_NAME,
        f"last observed {used_contents(down=0)}"),
    (Fault.MOVED_PANEL_LOSES_THE_FOCUS, FIREFOX_ON_LINUX, MOVED_CONTENTS_CASE_NAME,
        f"last observed {used_contents(focused="Search")}"),
    (Fault.REOPENED_PANEL_LOSES_THE_SCROLL_POSITION, CHROME_ON_WINDOWS, MOVED_CONTENTS_CASE_NAME,
        "open the moved panel by its strip: expected the contents unchanged within"),
    (Fault.OPENED_PANEL_LEAVES_A_GROWN_BOX_ABOVE_ITS_PLACE, SAFARI_ON_MAC, GROWN_BOX_CASE_NAME,
        "open the panel by its strip: expected the box 2800 pixels down within"),
    (Fault.UNDOCKED_TAB_LEAVES_A_GROWN_BOX_ABOVE_ITS_PLACE, FIREFOX_ON_WINDOWS, GROWN_BOX_CASE_NAME,
        "click 'Undock': expected the box 2800 pixels down within"),
    (Fault.HIDE_BUTTON_DOES_NOTHING, LINUX_DESKTOP, HIDDEN_PANEL_CASE_NAME,
        "click 'Hide Spawn areas': expected the strip of the panel with the keys within"),
    (Fault.HIDDEN_PANEL_LEAVES_THE_KEYS_OUTSIDE, SAFARI_ON_MAC, HIDDEN_PANEL_CASE_NAME,
        "click 'Hide Spawn areas': expected the strip of the panel with the keys within"),
    (Fault.SPACE_LEAVES_THE_PANEL_HIDDEN, CHROME_ON_WINDOWS, HIDDEN_PANEL_CASE_NAME,
        "press Space on the strip: expected the panel open in its former size, its button with the keys within"),
    (Fault.CLICK_LEAVES_THE_PANEL_HIDDEN, MAC_DESKTOP, HIDDEN_PANEL_CASE_NAME,
        "click the strip: expected the panel open in its former size, its button with the keys within"),
    (Fault.PANEL_OPENS_IN_ANOTHER_SIZE, FIREFOX_ON_LINUX, HIDDEN_PANEL_CASE_NAME,
        "press Space on the strip: expected the panel open in its former size, its button with the keys within"),
    (Fault.TAB_KEY_LEAVES_OUT_THE_HIDE_BUTTON, WINDOWS_DESKTOP, KEYBOARD_CASE_NAME,
        "press Tab until Hide Spawn areas has the keys: expected one other control with the keys after each press "
        "within"),
    (Fault.RIGHT_KEY_LEAVES_THE_PANEL_ITS_SIZE, FIREFOX_ON_LINUX, KEYBOARD_CASE_NAME,
        "press Right on the border of the panel: expected the border with the keys further right, "
        "and the end of the panel as well within 10.0 seconds; last observed (0"),
    (Fault.MOVED_BORDER_LOSES_THE_KEYS, CHROME_ON_WINDOWS, KEYBOARD_CASE_NAME,
        "press Right on the border of the panel: expected the border with the keys further right, "
        "and the end of the panel as well within 10.0 seconds; last observed no border with the keys"),
    (Fault.PICKED_EDGE_LEAVES_THE_PANEL, SAFARI_ON_MAC, KEYBOARD_CASE_NAME,
        "press Enter on 'Right edge': expected the panel at the right side, with the keys on the button of its menu "
        "within 10.0 seconds; last observed [(False, True)]"),
    (Fault.MOVED_PANEL_LOSES_THE_KEYS, LINUX_DESKTOP, KEYBOARD_CASE_NAME,
        "press Enter on 'Right edge': expected the panel at the right side, with the keys on the button of its menu "
        "within 10.0 seconds; last observed [(True, False)]"),
    (Fault.MENU_KEYS_OPEN_NO_MENU, MAC_DESKTOP, KEYBOARD_CASE_NAME,
        "press Control+Enter on tab 1: expected a row of the menu with the keys within"),
    (Fault.DOCKED_TAB_LOSES_THE_KEYS, CHROME_ON_LINUX, KEYBOARD_CASE_NAME,
        "press Enter on 'Dock left': expected tab, tab*, plus; one at the left side; Pal Spawn Editor; "
        "the keys on tab 1 within 10.0 seconds; "
        "last observed 'tab, tab*, plus; one at the left side; Pal Spawn Editor'"),
    (Fault.BORDER_DRAG_MOVES_NOTHING, WINDOWS_DESKTOP, PANEL_BORDER_CASE_NAME,
        "drag the border to the right: expected the border at 376.0 within 10.0 seconds; last observed 256.0"),
    (Fault.BORDER_DRAG_SURVIVES_THE_RELEASE, FIREFOX_ON_LINUX, PANEL_BORDER_CASE_NAME,
        "move the pointer back after the release: expected the border at 376.0 for 1.0 seconds; last observed 256.0"),
    (Fault.ESCAPE_LEAVES_THE_BORDER_WHERE_IT_IS, SAFARI_ON_MAC, PANEL_BORDER_CASE_NAME,
        "press Escape during the drag: expected the border at 376.0 within 10.0 seconds; last observed 256.0"),
    (Fault.BORDER_DRAG_SURVIVES_ESCAPE, CHROME_ON_WINDOWS, PANEL_BORDER_CASE_NAME,
        "move the pointer after Escape: expected the border at 376.0 for 1.0 seconds; last observed 316.0"),
    (Fault.DOWN_LEAVES_THE_OPENED_PAGE, SAFARI_ON_MAC, CATEGORIES_CASE_NAME,
        "press Down on the opened page: expected the dropdown 'Language' further up than before within"),
    (Fault.CATEGORY_OPENS_NOTHING, CHROME_ON_LINUX, CATEGORIES_CASE_NAME,
        "click 'Licenses': expected the category 'Licenses' alone within 10.0 seconds; last observed ['Setup']"),
    (Fault.BACK_LEAVES_THE_CATEGORY, WINDOWS_DESKTOP, CATEGORIES_CASE_NAME,
        "click 'Back': expected the category 'Setup' alone within 10.0 seconds; last observed ['Licenses']"),
    (Fault.FORWARD_LEAVES_THE_CATEGORY, SAFARI_ON_MAC, CATEGORIES_CASE_NAME,
        "click 'Forward': expected the category 'Licenses' alone within 10.0 seconds; last observed ['Setup']"),
    (Fault.CATEGORY_FROM_THE_LIST_LOSES_ITS_PLACE, FIREFOX_ON_LINUX, REOPENED_CASE_NAME,
        "click 'Setup': expected the category 'Setup' at its place 100 within 10.0 seconds; last observed 200"),
    (Fault.BACK_LOSES_THE_PLACE_OF_THE_CATEGORY, WINDOWS_DESKTOP, REOPENED_CASE_NAME,
        "click 'Back': expected the category 'Setup' at its place 100 within 10.0 seconds; last observed 200"),
    (Fault.CATEGORY_STAYS_BESIDE_THE_NEXT, FIREFOX_ON_WINDOWS, CATEGORIES_CASE_NAME,
        "click 'Back': expected the category 'Setup' alone within 10.0 seconds; last observed ['Setup', 'Licenses']"),
    (Fault.HISTORY_BUTTON_LOSES_THE_KEYS, CHROME_ON_WINDOWS, HISTORY_KEYS_CASE_NAME,
        "click 'Back': expected the button 'Back' with the keys within 10.0 seconds; last observed []"),
    (Fault.HISTORY_BUTTON_DROPS_THE_SHORTCUTS, FIREFOX_ON_LINUX, HISTORY_KEYS_CASE_NAME,
        "press Alt+Left after a click on 'Forward': expected the category 'Setup' alone within 10.0 seconds; last "
        "observed ['Licenses']"),
    (Fault.BORDER_DRAG_MOVES_NOTHING, CHROME_ON_LINUX, PAGE_BORDER_CASE_NAME,
        "drag the border to the right: expected the border at"),
    (Fault.BORDER_DRAG_SURVIVES_THE_RELEASE, WINDOWS_DESKTOP, PAGE_BORDER_CASE_NAME,
        "move the pointer back after the release: expected the border at"),
    (Fault.ESCAPE_LEAVES_THE_BORDER_WHERE_IT_IS, FIREFOX_ON_WINDOWS, PAGE_BORDER_CASE_NAME,
        "press Escape during the drag: expected the border at"),
    (Fault.PAGES_LEAVE_THEIR_BORDER_ALONE, LINUX_DESKTOP, PAGE_BORDER_CASE_NAME,
        "drag the border between the pages: expected a wider search box in the docked page, "
        "and that of the other page further right within"),
    (Fault.BORDER_BRINGS_ITS_PAGE_INTO_USE, SAFARI_ON_MAC, PAGE_BORDER_CASE_NAME,
        "drag the border between the pages: expected tab, tab, tab*, plus; one | three within 10.0 seconds; "
        "last observed 'tab*, tab, tab, plus; one | three'"),
    (Fault.ARROW_KEYS_LEAVE_THE_BORDER_ALONE, MAC_DESKTOP, PAGE_BORDER_CASE_NAME,
        "press Right: expected the border further right within"),
    (Fault.RESIZED_PAGE_LOSES_THE_TYPED_TEXT, CHROME_ON_WINDOWS, BORDER_CONTENTS_CASE_NAME,
        "drag the border between the pages: expected the contents of both pages unchanged within 10.0 seconds; "
        f"last observed ({used_contents(text="", selected="", focused=NEW_TAB)}"),
    (Fault.RESIZED_PAGE_LOSES_THE_SELECTED_TEXT, FIREFOX_ON_LINUX, BORDER_CONTENTS_CASE_NAME,
        "drag the border between the pages: expected the contents of both pages unchanged within 10.0 seconds; "
        f"last observed ({used_contents(selected="", focused=NEW_TAB)}"),
    (Fault.RESIZED_PAGE_LOSES_THE_SCROLL_POSITION, SAFARI_ON_MAC, BORDER_CONTENTS_CASE_NAME,
        f"focused={NEW_TAB!r}), {used_contents(down=0, focused=NEW_TAB)})"),
    (Fault.DRAG_LEAVES_THE_NUMBER, CHROME_ON_WINDOWS, CONTROLS_CASE_NAME,
        "drag the number by 60: expected 'Overworld (%)' with another number than '100' and no selected text within"),
    (Fault.DRAG_SELECTS_THE_NUMBER, FIREFOX_ON_LINUX, CONTROLS_CASE_NAME,
        "drag the number by 60: expected 'Overworld (%)' with another number than '100' and no selected text within "
        "10.0 seconds; last observed ControlState(count=1, value='115', selected='115'"),
    (Fault.RELEASE_SELECTS_NOTHING, CHROME_ON_LINUX, CONTROLS_CASE_NAME,
        "release the dragged number: expected 'Overworld (%)' with '115', all of it selected"),
    (Fault.ESCAPE_KEEPS_THE_DRAGGED_NUMBER, SAFARI_ON_MAC, CONTROLS_CASE_NAME,
        "press Escape during the drag: expected 'Overworld (%)' with '115' and no selected text within"),
    (Fault.ENTER_DROPS_THE_TYPED_NUMBER, CHROME_ON_LINUX, CONTROLS_CASE_NAME,
        "type '250' after the drag and press Enter: expected 'Overworld (%)' with '250' within"),
    (Fault.ARROW_KEYS_LEAVE_THE_NUMBER, FIREFOX_ON_WINDOWS, CONTROLS_CASE_NAME,
        "press Up: expected 'Dungeon (%)' with '251' within"),
    (Fault.ENTER_TAKES_AN_ENTRY_THAT_IS_NO_NUMBER, SAFARI_ON_MAC, CONTROLS_CASE_NAME,
        "type 'x' and press Enter: expected 'Dungeon (%)' with '250' within"),
    (Fault.ESCAPE_KEEPS_THE_TYPED_NUMBER, CHROME_ON_WINDOWS, CONTROLS_CASE_NAME,
        "type '7' and press Escape: expected 'Dungeon (%)' with '250' within"),
    (Fault.DISABLED_NUMBER_TAKES_A_DRAG, FIREFOX_ON_LINUX, CONTROLS_CASE_NAME,
        "drag the disabled number and type: expected 'Level Cap: Level' disabled with '80' for"),
    (Fault.SWITCH_IGNORES_A_CLICK, SAFARI_ON_MAC, CONTROLS_CASE_NAME,
        "click 'Level Cap': expected 'Level Cap' with 'On' within"),
    (Fault.SWITCH_ENABLES_NO_LEVEL, CHROME_ON_LINUX, CONTROLS_CASE_NAME,
        "click 'Level Cap': expected 'Level Cap: Level' enabled within"),
    (Fault.SPACE_LEAVES_THE_SWITCH, FIREFOX_ON_WINDOWS, CONTROLS_CASE_NAME,
        "press the space bar: expected 'Level Cap' with 'Off' within"),
    (Fault.SCALE_MODE_IGNORES_A_CHOICE, SAFARI_ON_MAC, CONTROLS_CASE_NAME,
        "choose 'Random' in the dropdown: expected the dropdown 'Scale Mode' with 'Random' within"),
    (Fault.OPTION_IGNORES_A_CLICK, CHROME_ON_WINDOWS, CONTROLS_CASE_NAME,
        "click 'Random Weight Range': expected 'Random Weight Range' with 'On' within"),
    (Fault.ARROW_KEYS_LEAVE_THE_OPTION, FIREFOX_ON_LINUX, CONTROLS_CASE_NAME,
        "press Down: expected 'Rarity-Based Weights' with 'On' within"),
    (Fault.WEIGHT_IGNORES_A_NUMBER, SAFARI_ON_MAC, CONTROLS_CASE_NAME,
        "type '75' and press Enter: expected 'Weight Of Each Rarity: Rarity 1' with '75' within"),
    (Fault.TAB_KEY_LEAVES_OUT_THE_DESCRIPTION, FIREFOX_ON_WINDOWS, CONTROLS_CASE_NAME,
        "press Tab in 'Random Weight Range: Minimum': expected 'Show more Random Weight Range' with the keys within"),
    (Fault.CLICK_LEAVES_THE_DESCRIPTION_CUT, MAC_DESKTOP, DESCRIPTION_CASE_NAME,
        "click the button: expected one button 'Show less Overworld' within"),
    (Fault.CLICK_LEAVES_THE_DESCRIPTION_OPEN, SAFARI_ON_MAC, DESCRIPTION_CASE_NAME,
        "click the text: expected one button 'Show more Overworld' within"),
    (Fault.RELOAD_FORGETS_THE_RANDOMIZER, CHROME_ON_LINUX, SAVING_CASE_NAME,
        "reload the page: expected 'Overworld (%)' with '250' within"),
    (Fault.WHEEL_LEAVES_THE_RANDOMIZER, FIREFOX_ON_WINDOWS, SAVING_CASE_NAME,
        "scroll to 'Auto-Restore Settings': expected 'Auto-Restore Settings' in reach, or further up than before "
        "within"),
    (Fault.AUTO_RESTORE_OFF_KEEPS_THE_VALUES, SAFARI_ON_MAC, SAVING_CASE_NAME,
        "reload the page without its values: expected 'Overworld (%)' with '100' within"),
    (Fault.RELOAD_TURNS_AUTO_RESTORE_ON, CHROME_ON_WINDOWS, SAVING_CASE_NAME,
        "reload the page without its values: expected 'Auto-Restore Settings' with 'Off' within"),
    (Fault.DAMAGED_SETTINGS_SHOW_NO_MESSAGE, FIREFOX_ON_LINUX, SAVING_CASE_NAME,
        "damage the saved settings and reload the page: expected a message 'RandomizerSettings.json could not be "
        "read. The randomizer settings have their default values.' within"),
    (Fault.DAMAGED_SETTINGS_KEEP_THE_SWITCH_OFF, SAFARI_ON_MAC, SAVING_CASE_NAME,
        "reload the page with damaged settings: expected 'Auto-Restore Settings' with 'On' within"),
)


# The cases on the simulated app with one fault planted.
class PlantedFaultTests(unittest.TestCase):
    # Each planted fault fails its case with a message that names what went wrong, and the evidence is printed.
    def test_each_planted_fault_fails_its_case(self) -> None:
        for fault, profile, case_name, message in PLANTED:
            with self.subTest(fault=fault.name, target=profile.name):
                simulated = SimulatedTarget(profile, frozenset({fault}))

                with self.assertRaises(StepFailure) as raised:
                    simulated.run_case(case_name)

                self.assertIn(message, str(raised.exception))
                self.assertIn("::error title=", simulated.output.getvalue())

    # Every fault is planted at least once, so that no fault of the simulated app goes untested.
    def test_every_fault_is_planted(self) -> None:
        self.assertEqual(set(Fault), {fault for fault, _, _, _ in PLANTED})
