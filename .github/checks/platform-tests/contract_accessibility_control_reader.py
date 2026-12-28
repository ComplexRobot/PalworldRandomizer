# Contract tests of the macOS driver's reads of a page whose controls give no answer, and of one with a closed section.
# They run the driver's own code on every system, on a stand-in for the accessibility calls.
import unittest
from collections.abc import Iterator
from contextlib import contextmanager, nullcontext
from unittest import mock

from driver.control_left_error import ControlLeftError
from driver.repeating_control_reader import READS
from driver.role import Role
from macos.accessibility_attributes import CHILDREN, ROLE, ROLE_DESCRIPTION, SUBROLE, TITLE, VALUE
from macos.accessibility_control_reader import ATTRIBUTES, AccessibilityControlReader
from macos.no_answer import NoAnswer

WINDOW = 1
BUTTON = 2
SILENCE = "the app gave no answer when asked to read the button, for 5.0 seconds"


# The attributes of the window that holds the elements.
def window_element(*children: int) -> dict[str, object]:
    return {ROLE: "AXWindow", TITLE: "App", CHILDREN: list(children)}


# The window with one button.
ELEMENTS = {
    WINDOW: window_element(BUTTON),
    BUTTON: {ROLE: "AXButton", TITLE: "New tab"},
}

# A window with a closed section, the HTML element details, as the layout test details-summary.html of WebKit says that
# macOS lists it: a group that holds a triangle with the name of the section.
SECTION = 3
SECTION_NAME = 4
SECTION_ELEMENTS = {
    WINDOW: window_element(SECTION),
    SECTION: {ROLE: "AXGroup", SUBROLE: "AXDetails", ROLE_DESCRIPTION: "details", CHILDREN: [SECTION_NAME]},
    SECTION_NAME: {ROLE: "AXDisclosureTriangle", SUBROLE: "AXSummary", TITLE: "Licenses"},
}

# A window with two rows of a menu, the first one with a check mark, as WebKit gives their values.
CHECKED_ROW = 5
OTHER_ROW = 6
MENU_ELEMENTS = {
    WINDOW: window_element(CHECKED_ROW, OTHER_ROW),
    CHECKED_ROW: {ROLE: "AXMenuItem", TITLE: "Deutsch", VALUE: 1},
    OTHER_ROW: {ROLE: "AXMenuItem", TITLE: "English", VALUE: 0},
}

# A window with a dropdown, whose value is the name of its choice.
DROPDOWN = 8
DROPDOWN_ELEMENTS = {
    WINDOW: window_element(DROPDOWN),
    DROPDOWN: {ROLE: "AXPopUpButton", TITLE: "Language", VALUE: "Deutsch"},
}

# A window with a number box and with a check box and two switches, of which the last one is on, as WebKit gives them.
NUMBER_BOX = 11
CHECK_BOX = 12
SWITCH = 13
SWITCH_THAT_IS_ON = 14
SETTING_ELEMENTS = {
    WINDOW: window_element(NUMBER_BOX, CHECK_BOX, SWITCH, SWITCH_THAT_IS_ON),
    NUMBER_BOX: {ROLE: "AXIncrementor", TITLE: "Seed", VALUE: 7654321.0},
    CHECK_BOX: {ROLE: "AXCheckBox", TITLE: "Show all files", VALUE: 0},
    SWITCH: {ROLE: "AXCheckBox", SUBROLE: "AXSwitch", TITLE: "Lock Seed", VALUE: 0},
    SWITCH_THAT_IS_ON: {ROLE: "AXCheckBox", SUBROLE: "AXSwitch", TITLE: "Cages", VALUE: 1},
}

# A window with a part of a page and the border beside it, which has the name of the part.
PART = 9
BORDER = 10
PART_NAME = "Categories"
BORDER_ELEMENTS = {
    WINDOW: window_element(PART, BORDER),
    PART: {ROLE: "AXGroup", TITLE: PART_NAME},
    BORDER: {ROLE: "AXSplitter", TITLE: PART_NAME},
}

# A browser window with a page that has no title.
PAGE = 7
PAGE_ELEMENTS = {
    WINDOW: window_element(PAGE),
    PAGE: {ROLE: "AXWebArea"},
}


# The macOS driver's reads of a window with the elements that each test gives it.
class AccessibilityControlReaderTests(unittest.TestCase):
    # Builds the reader of the window, which holds ELEMENTS and whose button answers.
    def setUp(self) -> None:
        self.elements = ELEMENTS
        self.silent_reads = 0
        self.button_reads = 0
        window = mock.Mock()
        window.element.side_effect = lambda: nullcontext(WINDOW)
        window.focused_element.side_effect = lambda: nullcontext(None)
        accessibility = mock.Mock(attributes=self.attributes)
        self.reader = AccessibilityControlReader(accessibility, mock.Mock(), window)

    # The attributes of the element. The button gives no answer to as many of its first reads as silent_reads counts.
    @contextmanager
    def attributes(self, element: int, names: tuple[str, ...]) -> Iterator[dict[str, object]]:
        if element == BUTTON:
            self.button_reads += 1

            if self.button_reads <= self.silent_reads:
                raise NoAnswer(SILENCE)

        yield dict.fromkeys(ATTRIBUTES) | self.elements[element]

    # The button gives no answer to every read but the last one allowed. That one returns the button.
    def test_a_control_without_an_answer_is_read_again(self) -> None:
        self.silent_reads = READS - 1

        self.assertEqual(["New tab"], [control.name for control in self.reader.read_controls().children])
        self.assertEqual(READS, self.button_reads)

    # A fault: the button never gives an answer. The read fails and names the call without an answer.
    def test_a_control_that_never_answers_fails_the_read_with_its_call(self) -> None:
        self.silent_reads = READS

        with self.assertRaisesRegex(ControlLeftError, SILENCE):
            self.reader.read_controls()

        self.assertEqual(READS, self.button_reads)

    # The driver lists the name of a closed section as a control, which a test can click to open the section.
    def test_the_name_of_a_section_is_a_control(self) -> None:
        self.elements = SECTION_ELEMENTS
        names = [control.name for control in self.reader.read_controls().walk()]

        self.assertEqual(["App", "details", "Licenses"], names)

    # The driver lists the page of a browser window as a document, also one without a title.
    def test_a_page_is_a_document(self) -> None:
        self.elements = PAGE_ELEMENTS
        page = self.reader.read_controls().children

        self.assertEqual([(Role.DOCUMENT, "")], [(control.role, control.name) for control in page])

    # The driver lists the border between two parts of a page as a separator, which tells it from the part.
    def test_a_border_is_a_separator(self) -> None:
        self.elements = BORDER_ELEMENTS
        controls = self.reader.read_controls().children

        self.assertEqual([Role.OTHER, Role.SEPARATOR], [control.role for control in controls])

    # The driver gives a dropdown the name of its choice as its value.
    def test_the_value_of_a_dropdown_is_its_choice(self) -> None:
        self.elements = DROPDOWN_ELEMENTS
        dropdown, = self.reader.read_controls().children

        self.assertEqual((Role.COMBO_BOX, "Language", "Deutsch"), (dropdown.role, dropdown.name, dropdown.value))

    # The driver gives a number box its number as its value, tells a switch from a check box, and takes the switch that
    # is on as selected.
    def test_a_number_box_has_its_number_and_a_switch_its_state(self) -> None:
        self.elements = SETTING_ELEMENTS
        controls = self.reader.read_controls().children

        self.assertEqual([(Role.NUMBER_BOX, "7654321", False), (Role.CHECK_BOX, "", False), (Role.SWITCH, "", False),
            (Role.SWITCH, "", True)], [(control.role, control.value, control.selected) for control in controls])

    # The driver takes the row of a menu that has the check mark as selected.
    def test_the_checked_row_of_a_menu_is_selected(self) -> None:
        self.elements = MENU_ELEMENTS
        rows = self.reader.read_controls().children

        self.assertEqual([("Deutsch", True), ("English", False)], [(row.name, row.selected) for row in rows])
