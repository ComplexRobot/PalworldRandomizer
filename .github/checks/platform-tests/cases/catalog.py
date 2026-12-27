from cases.border_cases import BORDER_CASES
from cases.case import Case
from cases.category_cases import CATEGORY_CASES
from cases.date_cases import DATE_CASES
from cases.docking_cases import docking_cases
from cases.docking_keys_cases import DOCKING_KEYS_CASES
from cases.drag_cases import drag_cases
from cases.drop_cases import DROP_CASES
from cases.language_cases import LANGUAGE_CASES
from cases.page_border_cases import page_border_cases
from cases.page_cases import page_cases
from cases.panel_cases import PANEL_CASES
from cases.panel_move_cases import panel_move_cases
from cases.scroll_cases import scroll_cases
from cases.search_cases import search_cases
from cases.shortcut_cases import shortcut_cases
from cases.tab_cases import tab_cases
from cases.target_profile import TargetProfile
from cases.window_cases import window_cases


# Every case that applies to the target, group by group in the order they run. A group is a file *_cases.py of this
# folder and has a line of its own here, so that two changes can each add one. The desktop app has the cases on the
# simulated app alone, where every key reaches the app. Two cases with one name are refused.
def cases_for(profile: TargetProfile) -> tuple[Case, ...]:
    cases = (
        *tab_cases(profile),
        *docking_cases(profile),
        *page_cases(profile),
        *search_cases(profile),
        *DROP_CASES,
        *CATEGORY_CASES,
        *drag_cases(profile),
        *LANGUAGE_CASES,
        *DATE_CASES,
        *panel_move_cases(profile),
        *scroll_cases(profile),
        *PANEL_CASES,
        *BORDER_CASES,
        *page_border_cases(profile),
        *shortcut_cases(profile.operating_system),
        *DOCKING_KEYS_CASES,
        *window_cases(profile),
    )
    names = [case.name for case in cases]
    duplicates = sorted({name for name in names if names.count(name) > 1})

    if duplicates:
        raise ValueError("Cases share a name: " + ", ".join(duplicates))

    return cases
