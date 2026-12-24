from cases.case import Case
from cases.drop_cases import DROP_CASES
from cases.language_cases import language_cases
from cases.operating_system import OperatingSystem
from cases.search_cases import search_cases
from cases.shortcut_cases import shortcut_cases
from cases.tab_cases import LINUX_TAB_CASES, TAB_CASES
from cases.target_profile import TargetProfile
from cases.window_cases import window_cases


# Every case that applies to the target, in the order they run: tabs, search box, drops, language list, shortcuts,
# window. Each name is written once here or built from the shortcut table, and two cases with one name are refused.
def cases_for(profile: TargetProfile) -> tuple[Case, ...]:
    system_cases = LINUX_TAB_CASES if profile.operating_system == OperatingSystem.LINUX else ()
    cases = (*TAB_CASES, *system_cases, *search_cases(profile), *DROP_CASES, *language_cases(profile),
        *shortcut_cases(profile), *window_cases(profile))
    names = [case.name for case in cases]
    duplicates = sorted({name for name in names if names.count(name) > 1})

    if duplicates:
        raise ValueError("Cases share a name: " + ", ".join(duplicates))

    return cases
