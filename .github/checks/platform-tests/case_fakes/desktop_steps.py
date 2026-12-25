from cases.case import Case
from cases.shortcut_cases import tab_keys_work_in_turn
from cases.window_cases import strip_leaves_the_window_buttons_clear

# The steps that the live tests of the desktop app share with no case of a browser. The tests of the cases run them on
# the simulated desktop app too, which shows that they pass on the right behavior and fail on a wrong one.
DESKTOP_STEPS = (
    Case("The keys bring back a tab and go from tab to tab", tab_keys_work_in_turn),
    Case("The strip leaves the window buttons clear", strip_leaves_the_window_buttons_clear),
)
