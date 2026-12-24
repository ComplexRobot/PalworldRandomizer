# Tests that each case fails on the simulated app with the fault planted that breaks the behavior it covers, and that
# its failure names the step, the expected state and the state last read.
import unittest

from case_fakes.fault import Fault
from case_fakes.profiles import (CHROME_ON_WINDOWS, FIREFOX_ON_LINUX, FIREFOX_ON_MAC, LINUX_DESKTOP, MAC_DESKTOP,
    SAFARI_ON_MAC, WINDOWS_DESKTOP)
from case_fakes.simulated_target import SimulatedTarget
from driver.step_failure import StepFailure

# Each planted fault, a target it is planted on, the case that must fail and a part of the failure's message.
PLANTED = (
    (Fault.PLUS_ADDS_A_LATE_SECOND_TAB, WINDOWS_DESKTOP, "The plus adds one selected tab",
        "click the plus: expected 2 tabs, the last selected for 1.0 seconds; last observed tab, tab*, tab, plus"),
    (Fault.PLUS_LEAVES_THE_SELECTION, CHROME_ON_WINDOWS, "The plus adds one selected tab",
        "click the plus: expected 2 tabs, the last selected within 10.0 seconds; last observed tab*, tab, plus"),
    (Fault.CLICK_SELECTS_NOTHING, WINDOWS_DESKTOP, "A click on a tab selects it",
        "click tab 1: expected tab 1 selected within 10.0 seconds"),
    (Fault.MIDDLE_CLICK_LEAVES_NO_UNDO_ITEM, MAC_DESKTOP, "A middle click closes a tab into an Undo item",
        "middle-click tab 2: expected an Undo item in the place of tab 2 within"),
    (Fault.CLOSE_BUTTON_DOES_NOTHING, LINUX_DESKTOP, "The X of a tab closes it into an Undo item",
        "click the X of tab 2: expected an Undo item in the place of tab 2 within"),
    (Fault.DOUBLE_CLICK_ON_AN_X_HITS_THE_NEXT_TAB, WINDOWS_DESKTOP, "A double-click on the X of a tab closes it alone",
        "double-click the X of tab 1: expected tab 2 selected, its search box holding 'three' within"),
    (Fault.UNDO_BRINGS_BACK_A_NEW_TAB, WINDOWS_DESKTOP, "A click on an Undo item brings its tab back",
        "click the Undo item: expected tab 2 selected, its search box holding 'two' within"),
    (Fault.UNDO_PUTS_THE_TAB_LAST, FIREFOX_ON_LINUX, "A click on an Undo item brings its tab back",
        "click the Undo item: expected tab 2 selected, its search box holding 'two' within"),
    (Fault.DRAG_MOVES_NOTHING, WINDOWS_DESKTOP, "Dragging a tab reorders the tabs",
        "drag tab 1 past the middle of tab 2: expected the dragged tab second within"),
    (Fault.DRAG_SURVIVES_A_RELEASE_OVER_ANOTHER_WINDOW, WINDOWS_DESKTOP,
        "A release over another window ends a tab drag",
        "move the pointer across the strip after the release: expected tab, tab*, tab, plus unchanged"),
    (Fault.DRAG_SURVIVES_A_RELEASE_OVER_ANOTHER_WINDOW, MAC_DESKTOP, "A release over another window ends a tab drag",
        "move the pointer across the strip after the release: expected tab, tab*, tab, plus unchanged"),
    (Fault.DRAG_SURVIVES_A_RELEASE_OVER_ANOTHER_WINDOW, FIREFOX_ON_LINUX,
        "A release over another window ends a tab drag",
        "move the pointer across the strip after the release: expected tab, tab*, tab, plus unchanged"),
    (Fault.TYPING_IGNORES_THE_CARET, MAC_DESKTOP, "Alt+Left and Alt+Right move the caret by a word",
        "type 'x': expected the search box holding 'alpha xbeta' with the caret at 7 within"),
    (Fault.WORD_MOVES_BY_ONE_CHARACTER, SAFARI_ON_MAC, "Alt+Left and Alt+Right move the caret by a word",
        "press Alt+Left: expected 'alpha beta' with the caret at 6 within"),
    (Fault.SHORTCUT_TYPES_ITS_CHARACTER, MAC_DESKTOP, "Command+[ does nothing while no page has a history",
        "press the key: expected tab*, plus; search box 'pal' caret 3 unchanged for 1.0 seconds"),
    (Fault.SHORTCUT_TYPES_ITS_CHARACTER, WINDOWS_DESKTOP, "Control+4 does nothing with 3 tabs",
        "press the key: expected tab*, tab, tab, plus; search box 'one' caret 3 unchanged for 1.0 seconds"),
    (Fault.MAC_TAKES_CONTROL_FOR_COMMAND, MAC_DESKTOP, "Control+T does nothing, then Command+T adds a selected tab",
        "press the key: expected tab, tab, tab*, plus; search box 'three' caret 5 unchanged for 1.0 seconds"),
    (Fault.MAC_TAKES_CONTROL_FOR_COMMAND, MAC_DESKTOP, "Control+1 does nothing, then Command+1 selects tab 1",
        "press the key: expected tab, tab, tab*, plus; search box 'three' caret 5 unchanged for 1.0 seconds"),
    (Fault.NEXT_TAB_STOPS_AT_THE_LAST, WINDOWS_DESKTOP, "Control+Tab on the last tab selects the first",
        "press Control+Tab: expected tab 1 selected, its search box holding 'one' within"),
    (Fault.NEXT_TAB_STOPS_AT_THE_LAST, MAC_DESKTOP, "Shift+Command+[ on the first tab selects the last",
        "press Shift+Command+[: expected tab 3 selected, its search box holding 'three' within"),
    (Fault.NEXT_AND_PREVIOUS_TAB_ARE_SWAPPED, WINDOWS_DESKTOP, "Control+Tab selects the next tab",
        "press Control+Tab: expected tab 3 selected, its search box holding 'three' within"),
    (Fault.NEXT_AND_PREVIOUS_TAB_ARE_SWAPPED, LINUX_DESKTOP, "Control+Shift+Tab on the first tab selects the last",
        "press Control+Shift+Tab: expected tab 3 selected, its search box holding 'three' within"),
    (Fault.NEXT_AND_PREVIOUS_TAB_ARE_SWAPPED, FIREFOX_ON_MAC, "Shift+Command+[ selects the previous tab",
        "press Shift+Command+[: expected tab 1 selected, its search box holding 'one' within"),
    (Fault.SECOND_CYCLING_KEY_DOES_NOTHING, WINDOWS_DESKTOP,
        "Control+Tab twice, then Control+Shift+Tab twice go from tab to tab",
        "press Control+Tab: expected tab 1 selected, its search box holding 'one' within"),
    (Fault.SECOND_CYCLING_KEY_DOES_NOTHING, MAC_DESKTOP,
        "Shift+Command+] twice, then Shift+Command+[ twice go from tab to tab",
        "press Shift+Command+]: expected tab 1 selected, its search box holding 'one' within"),
    (Fault.NINTH_DIGIT_SELECTS_THE_LAST_TAB, CHROME_ON_WINDOWS, "Control+9 does nothing with 3 tabs",
        "press the key: expected tab*, tab, tab, plus; search box 'one' caret 3 unchanged for 1.0 seconds"),
    (Fault.CLOSE_SELECTS_THE_TAB_TO_THE_LEFT, LINUX_DESKTOP, "Control+W closes the selected tab into an Undo item",
        "press Control+W: expected tab 2 selected, its search box holding 'three' within"),
    (Fault.HISTORY_KEY_MOVES_THE_CARET, WINDOWS_DESKTOP, "Alt+Left does nothing while no page has a history",
        "press the key: expected tab*, plus; search box 'pal' caret 3 unchanged for 1.0 seconds"),
    (Fault.SHORTCUTS_DO_NOTHING, WINDOWS_DESKTOP, "Control+T adds a selected tab",
        "press Control+T: expected a fourth tab, selected, its search box empty within"),
    (Fault.WRAPPED_TABS_COVER_THE_WINDOW_BUTTONS, WINDOWS_DESKTOP, "The strip leaves the window buttons clear",
        "read the strip with the tabs in two rows: expected no tab, button or text box over a window button within"),
    (Fault.MOVE_DOES_NOTHING, MAC_DESKTOP, "Dragging the strip moves the window",
        "drag empty strip space: expected the window at Rectangle(left=160, top=140, width=800, height=600)"),
    (Fault.RESIZE_DOES_NOTHING, LINUX_DESKTOP, "Dragging the corner resizes the window",
        "drag the bottom right corner: expected the window 840x630 or larger within"),
    (Fault.MAXIMIZE_DOES_NOTHING, WINDOWS_DESKTOP, "The window buttons maximize, restore and minimize",
        "click Maximize: expected the window maximized within"),
    (Fault.MINIMIZE_DOES_NOTHING, LINUX_DESKTOP, "The window buttons maximize, restore and minimize",
        "click Minimize: expected the window minimized within"),
    (Fault.DOUBLE_CLICK_MAXIMIZES_ONLY_FOR_A_MOMENT, MAC_DESKTOP,
        "A double-click on empty strip space maximizes and restores",
        "double-click empty strip space: expected the window maximized for 1.0 seconds"),
    (Fault.DOUBLE_CLICK_ON_A_TAB_MAXIMIZES, WINDOWS_DESKTOP,
        "A double-click on empty strip space maximizes and restores",
        "double-click a tab: expected the window normal for 1.0 seconds"),
    (Fault.DOUBLE_CLICK_ON_THE_ICON_MAXIMIZES, LINUX_DESKTOP,
        "A double-click on empty strip space maximizes and restores",
        "double-click the app icon: expected the window normal for 1.0 seconds"),
    (Fault.WINDOW_BUTTON_KEEPS_THE_KEYS, LINUX_DESKTOP, "Keys reach the app after a click on a window button",
        "press Control+T: expected 2 tabs within"),
    (Fault.BROWSER_DRAWS_WINDOW_BUTTONS, CHROME_ON_WINDOWS, "A browser page shows no window buttons",
        "read the app's controls: expected no window button in the page; last observed Minimize, Maximize, Close"),
    (Fault.UNCAUGHT_ERROR_ON_A_MIDDLE_CLICK, FIREFOX_ON_LINUX, "A middle click closes a tab into an Undo item",
        "middle-click tab 2: expected no uncaught error; last observed 1 uncaught errors: NullReferenceException in "
        "the strip"),
    (Fault.EXITS_ON_A_NEW_TAB_KEY, MAC_DESKTOP, "Command+T adds a selected tab",
        "press Command+T: expected the app still running; last observed the app exited"),
    (Fault.WINDOW_CLOSE_DOES_NOTHING, MAC_DESKTOP, "The Close button ends the app with no error",
        "click Close: expected the app exited within 10.0 seconds; last observed the app still running"),
    (Fault.ERROR_ON_CLOSE, WINDOWS_DESKTOP, "The Close button ends the app with no error",
        "click Close: expected no uncaught error; last observed 1 uncaught errors: ObjectDisposedException on the way "
        "out"),
    (Fault.MINIMIZE_EXITS_THE_APP, LINUX_DESKTOP, "The window buttons maximize, restore and minimize",
        "click Minimize: expected the app still running; last observed the app exited"),
    (Fault.SHORTCUTS_DO_NOTHING, SAFARI_ON_MAC, "Command+3 selects tab 3",
        "press Command+3: expected tab 3 selected, its search box holding 'three' within"),
    (Fault.SHORTCUTS_DO_NOTHING, FIREFOX_ON_MAC, "Shift+Command+] selects the next tab",
        "press Shift+Command+]: expected the key delivered to the page in Firefox 162.0 on macOS, as KEPT_CHORDS says; "
        "last observed the page lost the focus with 2 browser tabs, 1 closed"),
    (Fault.SHORTCUTS_KEEP_THEIR_DEFAULT, CHROME_ON_WINDOWS, "Control+4 does nothing with 3 tabs",
        "press Control+4: expected the page to cancel the key, so that the browser leaves it alone; last observed "
        "Control+4 delivered to the page and handled by the browser as well with 2 browser tabs, 1 closed"),
    (Fault.SHORTCUTS_KEEP_THEIR_DEFAULT, FIREFOX_ON_LINUX, "Control+9 does nothing with 3 tabs",
        "press Control+9: expected the page to cancel the key, so that the browser leaves it alone; last observed"),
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
