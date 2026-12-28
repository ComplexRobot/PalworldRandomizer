# Contract tests of the Linux driver's reads of the accessibility bus when a control leaves during a read, when one that
# stays answers with an error and when no answer comes in time. They run the driver's own code on every system, on
# stand-ins for PyGObject whose errors have the texts of GDBus, libdbus, libatspi and the message bus.
import importlib
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

from driver.driver_error import DriverError
from driver.role import Role as ControlRole
from driver.synchronizer import wait_until
from driver.transient_error import TransientError
from fakes.fake_accessible import NO_CONTROL, NO_CONTROL_OF_ATK, FakeAccessible, no_interface
from fakes.fake_atspi import Role, fake_bindings
from fakes.fake_bus_error import GONE_CODE, FakeBusError
from fakes.fake_clock import FakeClock

PROCESS = 7
READ = "read the controls of the app's frame"

# The name of a part of a page and of the border beside it.
PART_NAME = "Categories"

# The text of the message bus for an app that ended during a call, and those of libdbus and libatspi for one that gave
# no answer in time.
ENDED = "Message recipient disconnected from message bus without replying"
NO_REPLIES = ("Did not receive a reply. Possible causes include: the remote application did not send a reply, the "
    "message bus security policy blocked the reply, the reply timeout expired, or the network connection was broken.",
    "timeout from dbind")


# The Linux driver's reads of an app with one frame that holds a tab and a button.
class AtspiControlReaderTests(unittest.TestCase):
    # Loads the driver's modules on the stand-ins.
    def setUp(self) -> None:
        self.tab = FakeAccessible(Role.PAGE_TAB, "New Tab")
        self.button = FakeAccessible(Role.PUSH_BUTTON, "New tab")
        self.frame = FakeAccessible(Role.FRAME, "App", self.tab, self.button)
        self.app = FakeAccessible(None, "", self.frame, process_id=PROCESS)
        desktop = FakeAccessible(None, "", self.app)

        with mock.patch.dict(sys.modules, fake_bindings(desktop)):
            self.windows = importlib.import_module("linux.accessible_windows").AccessibleWindows()
            reader = importlib.import_module("linux.atspi_control_reader").AtspiControlReader
            self.reader = reader(self.windows, SimpleNamespace(process_id=PROCESS))

    # The names of the controls that the frame holds in one read of the driver.
    def names(self) -> list[str]:
        return [control.name for control in self.reader.read_controls().children]

    # The control is in the listing and leaves before it is read whole. GDBus answers that it does not exist, or, when
    # the call already waited, that it lacks the interface, and libatspi may know that it is gone. When asked for the
    # number of its children, libatspi drops the error. The reader reads again and returns the controls that are left.
    def test_a_control_that_leaves_between_the_listing_and_its_read_is_read_again(self) -> None:
        for method, leaving in (("get_role", FakeBusError(no_interface("Accessible"))),
            ("get_extents", FakeBusError(no_interface("Component"))), ("get_extents", FakeBusError(NO_CONTROL)),
            ("get_extents", FakeBusError(NO_CONTROL_OF_ATK)), ("get_child_count", FakeBusError(NO_CONTROL)),
            ("get_name", FakeBusError("The application no longer exists", GONE_CODE))):
            with self.subTest(method=method, leaving=leaving.message):
                self.setUp()
                self.tab.leaves_during = method
                self.tab.leaving = leaving

                self.assertEqual(["New tab"], self.names())
                self.assertEqual(2, self.frame.calls.count("get_extents"))

    # The caret of a text box is where the text box reports it. When it reports none, as WebKitGTK does for an empty
    # one, the caret of an empty text box is at its start, and one that holds a text has none.
    def test_a_text_box_without_a_reported_caret_has_one_only_while_it_is_empty(self) -> None:
        for text, offset, caret in (("pal", 2, 2), ("pal", 0, 0), ("", 0, 0), ("", -1, 0), ("pal", -1, None)):
            with self.subTest(text=text, offset=offset):
                search = FakeAccessible(Role.ENTRY, "Search")
                search.text = text
                search.caret_offset = offset
                self.frame.add_child(search)
                box = self.reader.read_controls().children[-1]
                self.assertEqual((text, caret), (box.value, box.caret))

    # The bus tells of a tab that it is selected, and of a row of a menu with a check mark that it is checked. The
    # driver takes both as selected.
    def test_a_selected_control_and_a_checked_one_are_selected(self) -> None:
        for state in ("selected", "checked"):
            with self.subTest(state=state):
                self.setUp()
                self.tab.states.add(state)
                self.assertEqual([True, False], [control.selected for control in self.reader.read_controls().children])

    # The border between two parts of a page is a separator, which tells it from the part of the same name.
    def test_a_border_is_a_separator(self) -> None:
        self.frame.add_child(FakeAccessible(Role.SECTION, PART_NAME))
        self.frame.add_child(FakeAccessible(Role.SEPARATOR, PART_NAME))

        self.assertEqual([ControlRole.OTHER, ControlRole.SEPARATOR],
            [control.role for control in self.reader.read_controls().children[-2:]])

    # The value of a number box is its number as the page writes it, although the bus gives 0.1 as WebKit counts it.
    def test_the_value_of_a_number_box_is_its_number(self) -> None:
        for number, text in ((7654321.0, "7654321"), (0.10000000149011612, "0.1"), (0.0, "0")):
            with self.subTest(text=text):
                box = FakeAccessible(Role.SPIN_BUTTON, "Seed")
                box.number = number
                self.frame.add_child(box)
                found = self.reader.read_controls().children[-1]
                self.assertEqual((ControlRole.NUMBER_BOX, "Seed", text), (found.role, found.name, found.value))

    # The bus lists a switch as a toggle button, as it lists a button that opens a list. The role that the page gives it
    # tells the two apart.
    def test_a_switch_is_no_button_and_is_selected_while_it_is_on(self) -> None:
        opener = FakeAccessible(Role.TOGGLE_BUTTON, "Language")
        self.frame.add_child(opener)

        for states in (set(), {"checked"}):
            switch = FakeAccessible(Role.TOGGLE_BUTTON, "Lock Seed")
            switch.attributes = {"xml-roles": "switch"}
            switch.states = states
            self.frame.add_child(switch)

        self.assertEqual([(ControlRole.BUTTON, False), (ControlRole.SWITCH, False), (ControlRole.SWITCH, True)],
            [(control.role, control.selected) for control in self.reader.read_controls().children[-3:]])

    # A check box is selected while it is on.
    def test_a_check_box_is_selected_while_it_is_on(self) -> None:
        for states in (set(), {"checked"}):
            check_box = FakeAccessible(Role.CHECK_BOX, "Lamball")
            check_box.states = states
            self.frame.add_child(check_box)

        self.assertEqual([(ControlRole.CHECK_BOX, False), (ControlRole.CHECK_BOX, True)],
            [(control.role, control.selected) for control in self.reader.read_controls().children[-2:]])

    # The value of a dropdown is the name of its selected choice, which the bus lists in a menu. The driver lists no
    # choices as controls.
    def test_a_dropdown_has_the_name_of_its_selected_choice_as_its_value(self) -> None:
        choices = [FakeAccessible(Role.MENU_ITEM, name) for name in ("English", "Deutsch")]
        choices[1].states.add("selected")
        self.frame.add_child(FakeAccessible(Role.COMBO_BOX, "Language", FakeAccessible(Role.MENU, "", *choices)))

        dropdown = self.reader.read_controls().children[-1]

        self.assertEqual((ControlRole.COMBO_BOX, "Language", "Deutsch", ()),
            (dropdown.role, dropdown.name, dropdown.value, dropdown.children))

    # Firefox lists no choices of a closed dropdown and gives the name of the selected one as an attribute.
    def test_a_dropdown_without_listed_choices_has_its_attribute_as_its_value(self) -> None:
        dropdown = FakeAccessible(Role.COMBO_BOX, "Language")
        dropdown.attributes = {"valuetext": "Deutsch"}
        self.frame.add_child(dropdown)
        self.assertEqual("Deutsch", self.reader.read_controls().children[-1].value)

    # When the page changes a closed dropdown by itself, Chrome marks no choice as selected. The dropdown then tells the
    # place of the choice that it shows.
    def test_a_dropdown_without_a_selected_choice_has_the_one_at_its_place_as_its_value(self) -> None:
        choices = [FakeAccessible(Role.MENU_ITEM, name) for name in ("English", "Deutsch", "Français")]
        dropdown = FakeAccessible(Role.COMBO_BOX, "Language", FakeAccessible(Role.MENU, "", *choices))
        dropdown.attributes = {"posinset": "2"}
        self.frame.add_child(dropdown)
        self.assertEqual("Deutsch", self.reader.read_controls().children[-1].value)

    # The bus tells of a dropdown whether its list is open, or nothing about a list. The driver tells the same.
    def test_a_dropdown_tells_whether_its_list_is_open(self) -> None:
        for states, expanded in ((set(), None), ({"expandable"}, False), ({"expandable", "expanded"}, True)):
            with self.subTest(states=states):
                dropdown = FakeAccessible(Role.COMBO_BOX, "Language")
                dropdown.states = states
                self.frame.add_child(dropdown)
                self.assertEqual(expanded, self.reader.read_controls().children[-1].expanded)

    # While the choices of a dropdown are open, Chrome lists them as a second frame, which has no name. The window is
    # still the one of the app.
    def test_the_frame_of_open_choices_is_no_window(self) -> None:
        self.app.add_child(FakeAccessible(Role.FRAME))
        self.assertTrue(self.windows.has_one(PROCESS))
        self.assertEqual(["New Tab", "New tab"], self.names())

    # Chrome lists what its frame holds only once it was asked for the frame's attributes. The reader asks for them.
    def test_a_frame_that_lists_its_controls_only_when_asked_is_read_whole(self) -> None:
        self.frame.lists_children_when_asked = True

        self.assertEqual(["New Tab", "New tab"], self.names())

    # A browser lists the page that it shows and, in Firefox, those of its other tabs. Only the first is a document.
    def test_only_a_page_that_the_window_shows_is_a_document(self) -> None:
        shown = FakeAccessible(Role.DOCUMENT_WEB, "Palworld Randomizer")
        shown.states.add("showing")
        self.frame.add_child(shown)
        self.frame.add_child(FakeAccessible(Role.DOCUMENT_WEB, "New Tab"))

        self.assertEqual(["Palworld Randomizer"],
            [control.name for control in self.reader.read_controls().children if control.role is ControlRole.DOCUMENT])

    # A control without a name has the text that it shows as its name, as the title of a message in Firefox. One that
    # holds others keeps an empty name, and so does a text box without a name, whose text is its value.
    def test_a_text_is_the_name_of_the_control_that_shows_it_alone(self) -> None:
        for role, held, name in ((Role.SECTION, [], "Settings"), (Role.ENTRY, [], ""),
            (Role.SECTION, [FakeAccessible(Role.PUSH_BUTTON, "Close")], "")):
            with self.subTest(role=role, held=len(held)):
                control = FakeAccessible(role, "", *held)
                control.text = "Settings"
                self.frame.add_child(control)

                self.assertEqual(name, self.names()[-1])

    # A fault: a control that stays lacks an interface. The read fails at once with the error's own text.
    def test_a_control_that_stays_and_lacks_an_interface_fails_the_read(self) -> None:
        for method, interface in (("get_extents", "Component"), ("get_role", "Accessible")):
            with self.subTest(interface=interface):
                self.setUp()
                self.tab.errors[method] = FakeBusError(no_interface(interface))
                self.check_failure(f"{READ}: {no_interface(interface)}")

    # A fault: the bus reports another error. The read fails at once, also when the control leaves with that error.
    def test_another_error_fails_the_read(self) -> None:
        self.tab.errors["get_name"] = FakeBusError(ENDED)
        self.check_failure(f"{READ}: {ENDED}")

        self.setUp()
        self.tab.leaves_during = "get_name"
        self.tab.leaving = FakeBusError(ENDED)
        self.check_failure(f"{READ}: {ENDED}")

    # The app gives no answer in time to one question, which libatspi reports as an error or, for the number of
    # children, as -1. A wait reads again.
    def test_a_wait_goes_on_after_a_question_without_an_answer(self) -> None:
        for control, method, text in ((self.app, "get_child_count", NO_REPLIES[0]),
            *((self.tab, "get_role", text) for text in NO_REPLIES)):
            with self.subTest(method=method, text=text):
                control.first_errors[method] = FakeBusError(text)
                wait_until(FakeClock(), "read the controls", "both controls", self.names,
                    lambda names: names == ["New Tab", "New tab"], 1)

    # The app gives no answer in time to one question whose error libatspi drops: the one for its frame or the one for
    # the states of the selected tab. The read asks again and finds both.
    def test_a_read_asks_again_after_an_answer_that_was_lost_without_an_error(self) -> None:
        self.tab.states.add("selected")

        for control, method in ((self.app, "get_child_at_index"), (self.tab, "get_state_set")):
            with self.subTest(method=method):
                control.first_errors[method] = FakeBusError(NO_REPLIES[0])
                self.assertEqual([True, False], [found.selected for found in self.reader.read_controls().children])

    # A fault: the app answers no question. The read says so, and not that a control left or that the app has no window.
    def test_an_app_without_answers_does_not_pass_for_one_without_a_window(self) -> None:
        for method in ("get_child_count", "get_child_at_index"):
            with self.subTest(method=method):
                self.app.errors = {name: FakeBusError(NO_REPLIES[0]) for name in (method, "get_role")}

                with self.assertRaises(TransientError) as raised:
                    self.reader.read_controls()

                self.assertIs(TransientError, type(raised.exception))

    # Checks that the read fails with the message after one read of the frame, and with an error that ends a wait.
    def check_failure(self, message: str) -> None:
        with self.assertRaises(DriverError) as raised:
            self.reader.read_controls()

        self.assertNotIsInstance(raised.exception, TransientError)
        self.assertEqual(message, str(raised.exception))
        self.assertEqual(1, self.frame.calls.count("get_extents"))

    # The app's frame leaves the bus while the start looks for it. The search says that the one frame is not there yet
    # and finds it when it is back.
    def test_a_frame_that_leaves_during_the_start_is_not_there_yet(self) -> None:
        self.frame.errors["get_role"] = FakeBusError("The application no longer exists", GONE_CODE)
        self.assertFalse(self.windows.has_one(PROCESS))

        self.frame.errors.clear()
        self.assertTrue(self.windows.has_one(PROCESS))

    # A fault: the search for the frame meets another error. The start fails with it.
    def test_another_error_during_the_start_fails_the_search(self) -> None:
        self.frame.errors["get_role"] = FakeBusError(ENDED)

        with self.assertRaisesRegex(DriverError, ENDED):
            self.windows.has_one(PROCESS)
