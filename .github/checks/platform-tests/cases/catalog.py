from cases.case import Case
from cases.search_cases import search_cases
from cases.shortcut_cases import shortcut_cases
from cases.tab_cases import TAB_CASES
from cases.target_profile import TargetProfile
from cases.window_cases import window_cases


# Every case that applies to the target, in the order they run: tabs, search box, shortcuts, window. Each name is
# written once here or built from the shortcut table, and two cases with one name are refused.
def cases_for(profile: TargetProfile) -> tuple[Case, ...]:
    cases = TAB_CASES + search_cases(profile) + shortcut_cases(profile) + window_cases(profile)
    names = [case.name for case in cases]
    duplicates = sorted({name for name in names if names.count(name) > 1})

    if duplicates:
        raise ValueError("Cases share a name: " + ", ".join(duplicates))

    return cases
