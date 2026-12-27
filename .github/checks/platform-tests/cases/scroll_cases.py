from cases.case import Case
from cases.case_context import FIRST_TAB, CaseContext
from cases.docking_cases import pick_in_tab_menu
from cases.page_cases import CONTENTS
from cases.page_contents import PageContents
from cases.panel_cases import hide_panel, open_panel
from cases.target_profile import TargetProfile
from cases.window_edge import DOCK_ROWS, UNDOCK, WindowEdge

# The selector of what the main part of a page holds, of which only that of the selected tab shows.
MAIN_PART = ".main-part"

# How many notches the wheel turns at a time until the box is at its end.
NOTCHES = 20

# How far the box may be from its place, in CSS pixels, because browsers round it in their own ways.
TOLERANCE = 1


# A box in the main part of a page that the user scrolled to its end grows when the panel beside it hides, so that it no
# longer reaches that far. It is at its place again once the panel opens, and also once its tab docked and came back.
def grown_box_comes_back_to_its_place(context: CaseContext) -> None:
    hide_button = open_panel(context)
    contents = context.page_contents("put contents into the main part")
    contents.put(MAIN_PART, CONTENTS, grows=True)
    end = _scroll_to_the_end(context, contents)

    # Requires that the box is at its place after the step.
    def wait_back(step: str) -> None:
        context.settle(step, f"the box {end} pixels down", lambda: contents.read(CONTENTS).down,
            lambda down: abs(down - end) <= TOLERANCE)

    strip = hide_panel(context, hide_button)
    context.wait("hide the panel", f"the larger box less than {end} pixels down", lambda: contents.read(CONTENTS).down,
        lambda down: 0 < down < end - TOLERANCE)
    context.actions.click(strip.bounds.center)
    wait_back("open the panel by its strip")
    pick_in_tab_menu(context, FIRST_TAB, DOCK_ROWS[WindowEdge.TOP])
    pick_in_tab_menu(context, FIRST_TAB, UNDOCK)
    wait_back(f"click {UNDOCK!r}")


# Turns the wheel over the box until it scrolls no further, and returns how far down it then is.
def _scroll_to_the_end(context: CaseContext, contents: PageContents) -> float:
    text_box = context.wait("find the text box of the contents", "the text box with a place on the screen",
        lambda: context.locators().text_box(CONTENTS).bounds, lambda bounds: bounds.width > 0).center

    # Turns the wheel, and returns how far down the box was before and twice after that.
    def turn() -> list[float]:
        before = contents.read(CONTENTS).down
        context.actions.turn_wheel(text_box, NOTCHES)
        return [before, *(contents.read(CONTENTS).down for _ in range(2))]

    end, *_ = context.wait("turn the wheel until the end", "the box scrolled down and at rest", turn,
        lambda downs: downs[0] > 0 and len(set(downs)) == 1)
    return end


# The case of the scrolled boxes on the target. The driver of the desktop app brings no contents into its page.
def scroll_cases(profile: TargetProfile) -> tuple[Case, ...]:
    return () if profile.is_desktop else (Case("A box that grew is back at its place in its former size",
        grown_box_comes_back_to_its_place),)
