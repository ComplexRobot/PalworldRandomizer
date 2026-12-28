from cases.border_cases import BORDER_CASES
from cases.case import Case
from cases.category_cases import CATEGORY_CASES
from cases.date_cases import DATE_CASES
from cases.docking_cases import DOCKING_CASES
from cases.docking_keys_cases import DOCKING_KEYS_CASES
from cases.drag_cases import DRAG_CASES
from cases.drop_cases import DROP_CASES
from cases.language_cases import LANGUAGE_CASES
from cases.page_border_cases import PAGE_BORDER_CASES
from cases.page_cases import PAGE_CASES
from cases.panel_cases import PANEL_CASES
from cases.panel_move_cases import PANEL_MOVE_CASES
from cases.randomizer_cases import RANDOMIZER_CASES
from cases.scroll_cases import SCROLL_CASES
from cases.search_cases import search_cases
from cases.shortcut_cases import shortcut_cases
from cases.tab_cases import tab_cases
from cases.target_profile import TargetProfile
from cases.warning_cases import warning_cases
from cases.window_cases import window_cases


# Every case that applies to the target, group by group in the order they run. A group is a file *_cases.py of this
# folder and has a line of its own here, so that two changes can each add one. The desktop app has the cases on the
# simulated app alone, where every key reaches the app. A target whose driver brings no contents into a page has no
# case that needs them. Two cases with one name are refused.
def cases_for(profile: TargetProfile) -> tuple[Case, ...]:
    cases = (
        *tab_cases(profile),
        *DOCKING_CASES,
        *PAGE_CASES,
        *search_cases(profile),
        *DROP_CASES,
        *CATEGORY_CASES,
        *DRAG_CASES,
        *LANGUAGE_CASES,
        *DATE_CASES,
        *PANEL_MOVE_CASES,
        *SCROLL_CASES,
        *PANEL_CASES,
        *BORDER_CASES,
        *PAGE_BORDER_CASES,
        *RANDOMIZER_CASES,
        *shortcut_cases(profile.operating_system),
        *DOCKING_KEYS_CASES,
        *warning_cases(profile),
        *window_cases(profile),
    )
    applicable = tuple(case for case in cases if profile.brings_contents or not case.needs_contents)
    names = [case.name for case in applicable]
    duplicates = sorted({name for name in names if names.count(name) > 1})

    if duplicates:
        raise ValueError("Cases share a name: " + ", ".join(duplicates))

    return applicable
