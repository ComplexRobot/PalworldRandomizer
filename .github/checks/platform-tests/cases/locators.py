from collections.abc import Iterator
from dataclasses import replace

from cases.entry_kind import EntryKind
from cases.geometry import bottom, overlaps, right
from cases.strip_entry import StripEntry
from cases.strip_view import StripView
from cases.window_button import WindowButton
from driver.control import Control
from driver.point import Point
from driver.role import Role
from driver.step_failure import StepFailure

# The least width of empty strip space that a case clicks into.
LEAST_EMPTY_WIDTH = 16

# The roles of the controls that must leave the window buttons clear.
CLEARANCE_ROLES = frozenset({Role.TAB, Role.BUTTON, Role.TEXT_BOX})

# The names of the window buttons.
WINDOW_BUTTON_NAMES = frozenset(button.value for button in WindowButton)


# Finds the app's controls in the tree a driver read, by role, order and place, never by a test id. The tab strip is
# the one control with the role TAB_LIST, which holds the tabs. ARIA allows it no buttons, so another control with its
# name holds those of the strip. In the order of the screen, the BUTTON right after a tab is the tab's close button.
# Each other BUTTON is an Undo item, except the last, which is the plus.
class Locators:
    # Finds controls in the tree whose root holds the app window's content.
    def __init__(self, root: Control) -> None:
        self._root = root

    # The one control with the role TAB_LIST. Fails the step unless the tree holds exactly one.
    def tab_list(self) -> Control:
        return self._only(Role.TAB_LIST, "the tab strip")

    # The strip's entries. Fails the step when the strip holds no tab or does not end in the plus.
    def strip(self) -> StripView:
        controls = _in_rows([*_held(self.tab_list(), Role.TAB), *_held(self._strip_buttons(), Role.BUTTON)])
        entries: list[StripEntry] = []

        for control in controls:
            if control.role == Role.TAB:
                entries.append(StripEntry(EntryKind.TAB, control))
            elif entries and entries[-1].kind == EntryKind.TAB and entries[-1].close_button is None:
                entries[-1] = replace(entries[-1], close_button=control)
            else:
                entries.append(StripEntry(EntryKind.UNDO_ITEM, control))

        if all(entry.kind != EntryKind.TAB for entry in entries) or entries[-1].kind == EntryKind.TAB:
            raise StepFailure("read the tab strip", "at least one tab and the plus last",
                ", ".join(control.role.value for control in controls) or "no entry")

        return StripView((*entries[:-1], replace(entries[-1], kind=EntryKind.PLUS)))

    # The one text box, the search box of the selected tab's page. Fails the step unless the tree holds exactly one.
    def search_box(self) -> Control:
        return self._only(Role.TEXT_BOX, "the search box")

    # The close button beside the tab. Fails the step when no button comes right after the tab.
    def close_button(self, tab: StripEntry) -> Control:
        if tab.close_button is None:
            raise StepFailure("find the close button of a tab", "a button right after the tab", "none")

        return tab.close_button

    # The window buttons that the tree holds, by their names, outside the tab strip. Fails the step when two buttons
    # share a name, since the driver names each of the window's own buttons once, from the system's identity of it.
    def window_buttons(self) -> dict[WindowButton, Control]:
        found = [control for control in self._outside_strip()
            if control.role == Role.BUTTON and control.name in WINDOW_BUTTON_NAMES]
        names = [control.name for control in found]
        twice = sorted({name for name in names if names.count(name) > 1})

        if twice:
            raise StepFailure("find the window buttons", "at most one button of each name",
                ", ".join(twice) + " more than once")

        return {WindowButton(control.name): control for control in found}

    # The window button. Fails the step when the tree holds none.
    def window_button(self, button: WindowButton) -> Control:
        found = self.window_buttons().get(button)

        if found is None:
            raise StepFailure(f"find the {button.value} button", "a button of that name outside the tab strip",
                "none")

        return found

    # Every tab, button and text box that overlaps a window button, as pairs of the window button's name and the
    # control's outline line.
    def window_button_overlaps(self) -> list[str]:
        buttons = list(self.window_buttons().values())
        return [f"{button.name} and {next(control.outline(0))}" for button in buttons for control in self._root.walk()
            if control.role in CLEARANCE_ROLES and all(control is not other for other in buttons)
            and overlaps(button.bounds, control.bounds)]

    # The control without children right before the first tab in its row, outside the tab strip: the app icon. Fails
    # the step when the tree holds no such control.
    def app_icon(self) -> Control:
        first_tab = self.strip().tab(0).bounds
        icons = [control for control in self._outside_strip() if not control.children
            and control.role == Role.OTHER and right(control.bounds) <= first_tab.left
            and _in_row(control, first_tab.top, bottom(first_tab))]

        if not icons:
            raise StepFailure("find the app icon", "a control before the first tab in its row", "none")

        return max(icons, key=lambda icon: icon.bounds.left)

    # The middle of the empty strip space in the first row, between the last entry in that row and the next control
    # to its right outside the strip. Fails the step when that space is narrower than LEAST_EMPTY_WIDTH.
    def empty_strip_point(self) -> Point:
        first_tab = self.strip().tab(0).bounds
        row_top = first_tab.top
        row_bottom = bottom(first_tab)
        row_entries = [entry.bounds for entry in self.strip().entries if row_top <= entry.bounds.top < row_bottom]
        start = max(right(bounds) for bounds in row_entries)
        ends = [control.bounds.left for control in self._outside_strip() if not control.children
            and control.bounds.left >= start and _in_row(control, row_top, row_bottom)]
        end = min(ends, default=start)

        if end - start < LEAST_EMPTY_WIDTH:
            raise StepFailure("find empty strip space", f"at least {LEAST_EMPTY_WIDTH} wide after the last entry",
                f"{end - start} wide")

        return Point((start + end) / 2, (row_top + row_bottom) / 2)

    # The control that holds the buttons of the strip. Fails the step unless exactly one has the name of the tab strip.
    def _strip_buttons(self) -> Control:
        name = self.tab_list().name
        found = [control for control in self._root.walk() if control.role == Role.OTHER and control.name == name]

        if len(found) != 1:
            raise StepFailure("find the buttons of the tab strip", f"exactly one control {name!r} beside the tab list",
                f"{len(found)}")

        return found[0]

    # Every control outside the tab strip, depth first.
    def _outside_strip(self) -> Iterator[Control]:
        return _walk_except(self._root, (self.tab_list(), self._strip_buttons()))

    # The one control with the role. Fails the step unless the tree holds exactly one.
    def _only(self, role: Role, description: str) -> Control:
        found = [control for control in self._root.walk() if control.role == role]

        if len(found) != 1:
            raise StepFailure(f"find {description}", f"exactly one control with the role {role.value}",
                f"{len(found)}")

        return found[0]


# The controls of the role that the control holds, depth first.
def _held(control: Control, role: Role) -> Iterator[Control]:
    return (held for held in control.walk() if held.role == role)


# The controls row by row from the top, each row from the left. A row takes each control whose middle lies above the
# bottom of the row's first one.
def _in_rows(controls: list[Control]) -> list[Control]:
    rows: list[list[Control]] = []

    for control in sorted(controls, key=lambda control: control.bounds.center.top):
        if rows and control.bounds.center.top < bottom(rows[-1][0].bounds):
            rows[-1].append(control)
        else:
            rows.append([control])

    return [control for row in rows for control in sorted(row, key=lambda control: control.bounds.left)]


# The control and the controls it holds, depth first, without the left-out controls and the controls they hold.
def _walk_except(control: Control, left_out: tuple[Control, ...]) -> Iterator[Control]:
    if any(control is other for other in left_out):
        return

    yield control

    for child in control.children:
        yield from _walk_except(child, left_out)


# Whether the control's middle lies between the row's top and bottom.
def _in_row(control: Control, row_top: float, row_bottom: float) -> bool:
    return row_top <= control.bounds.center.top < row_bottom
