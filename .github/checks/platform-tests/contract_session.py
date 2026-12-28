# Contract tests of Session: the start, the cleanup and the evidence of one case on one target.
import importlib
import io
import subprocess
import sys
import unittest
from dataclasses import replace
from unittest import mock

from driver.driver_error import DriverError
from driver.page_account import PageAccount
from driver.permission_refused import PermissionRefused
from driver.point import Point
from driver.session import Session
from driver.step_failure import StepFailure
from fakes.controls import content, tab
from fakes.fake_camera import FakeCamera
from fakes.fake_target import FakeTarget

CASE_NAME = "plus adds a tab"


# Session on fakes.
class SessionTests(unittest.TestCase):
    # Builds a fresh fake target and output.
    def setUp(self) -> None:
        self.fake = FakeTarget()
        self.output = io.StringIO()

    # A session for the case on the fake target.
    def session(self, case_name: str = CASE_NAME) -> Session:
        return Session(case_name, self.fake.target, self.fake.clock, self.output)

    # A case that passes starts the app, stops it and prints nothing.
    def test_a_passing_case_starts_and_stops_the_app_and_prints_nothing(self) -> None:
        with self.session():
            self.fake.events.append("case")

        self.assertEqual(["start", "case", "stop"], self.fake.events)
        self.assertEqual("", self.output.getvalue())

    # A case reads the app's controls and waits for them through its session.
    def test_a_case_waits_for_the_controls_through_its_session(self) -> None:
        self.fake.control_reader.root = content(tab("New Tab", False), tab("Second", True))

        with self.session() as session:
            selected = session.waits.wait_until("add a tab", "the second tab selected",
                lambda: [control.name for control in session.read_controls().walk() if control.selected],
                lambda names: names == ["Second"], 5)

        self.assertEqual(["Second"], selected)

    # A fault: the case fails in the middle of a drag. The evidence is read and printed while the app still runs, then
    # the button comes up, the app stops and the failure reaches the caller.
    def test_a_failing_case_prints_its_evidence_then_cleans_up_and_raises(self) -> None:
        failure = StepFailure("drag the tab", "the tab at 100", "the tab at 140")

        with self.assertRaises(StepFailure) as raised:
            with self.session() as session:
                session.actions.press(Point(5, 5))
                raise failure

        self.assertIs(failure, raised.exception)
        self.assertEqual(["start", "move 5,5", "press left", "read controls", "read window", "release left", "stop"],
            self.fake.events)
        self.assertEqual([
            "::error title=plus adds a tab::StepFailure: drag the tab: expected the tab at 100; last observed the tab "
            "at 140",
            "Last press of the mouse by the case:",
            "0.0 seconds ago, left at 5,5",
            "Controls of the app window:",
            "document 'Palworld Randomizer' value '' at 40,40 size 900x600",
            "    tab 'New Tab' value '' selected at 40,40 size 200x30",
            "    button 'New tab' value '' at 240,40 size 30x30",
            "State of the app window:",
            "WindowState(title='Palworld Randomizer', bounds=Rectangle(left=40, top=40, width=900, height=600), "
            "visible=True, foreground=True, show_state=<ShowState.NORMAL: 'normal'>)",
            "Uncaught errors of the app:",
            "None.",
            "Output of app:",
            "started",
        ], self.output.getvalue().splitlines())

    # A fault: the app reports an uncaught error after the case's last step. The case fails at its end.
    def test_an_uncaught_error_by_the_end_fails_a_case_that_raised_nothing(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            with self.session():
                self.fake.app.errors.append("late error")

        self.assertEqual("the end of the case: expected no uncaught error; last observed 1 uncaught errors: late "
            "error", str(raised.exception))
        self.assertIn("Uncaught errors of the app:\nlate error\n", self.output.getvalue())
        self.assertEqual("stop", self.fake.events[-1])

    # An error that the case expects does not fail it.
    def test_an_expected_error_passes(self) -> None:
        with self.session() as session:
            session.waits.expect_error("planted")
            self.fake.app.errors.append("Error: planted")
            session.waits.wait_for_expected_errors("plant an error", 5)

        self.assertEqual("", self.output.getvalue())

    # A fault: the app reports an expected error twice, as an app that logs it in two places does. The case fails.
    def test_an_expected_error_that_comes_twice_fails_the_case(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            with self.session() as session:
                session.waits.expect_error("planted")
                self.fake.app.errors.extend(["Error: planted", "again: planted"])

        self.assertIn("expected no uncaught error; last observed 1 uncaught errors: again: planted",
            str(raised.exception))

    # A fault: the app never reports an expected error. The case fails at its end.
    def test_an_expected_error_that_stays_away_fails_the_case(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            with self.session() as session:
                session.waits.expect_error("planted")

        self.assertIn("the end of the case: expected each expected error; last observed no error with 'planted'",
            str(raised.exception))

    # A fault: the app exits during a case that raised nothing. The case fails at its end.
    def test_an_app_that_exited_by_the_end_fails_the_case(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            with self.session():
                self.fake.app.running = False

        self.assertIn("expected the app still running; last observed the app exited", str(raised.exception))

    # A case that ends the app on purpose and expects its clean exit passes, prints nothing and still stops the app.
    def test_an_expected_clean_exit_passes_and_the_app_is_still_stopped(self) -> None:
        with self.session() as session:
            self.fake.app.running = False
            session.expect_clean_exit("click Close", 5)

        self.assertEqual(["start", "stop"], self.fake.events)
        self.assertEqual("", self.output.getvalue())

    # A fault: the app still runs once the limit of an expected exit passed. The step fails and prints the evidence.
    def test_an_app_that_does_not_exit_fails_the_expected_exit(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            with self.session() as session:
                session.expect_clean_exit("click Close", 5)

        self.assertIn("click Close: expected the app exited within 5 seconds; last observed the app still running",
            str(raised.exception))
        self.assertIn("::error title=plus adds a tab::", self.output.getvalue())
        self.assertEqual("stop", self.fake.events[-1])

    # A fault: the app reports an uncaught error as it exits. The expected exit is not clean and fails.
    def test_an_uncaught_error_on_the_way_out_fails_the_expected_exit(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            with self.session() as session:
                self.fake.app.running = False
                self.fake.app.errors.append("ObjectDisposedException")
                session.expect_clean_exit("click Close", 5)

        self.assertIn("click Close: expected no uncaught error; last observed 1 uncaught errors: "
            "ObjectDisposedException", str(raised.exception))

    # A fault: an uncaught error turns up after the clean exit, before the case ends. The case fails at its end.
    def test_an_uncaught_error_after_an_expected_exit_fails_the_case_at_its_end(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            with self.session() as session:
                self.fake.app.running = False
                session.expect_clean_exit("click Close", 5)
                self.fake.app.errors.append("late")

        self.assertIn("the end of the case: expected no uncaught error", str(raised.exception))

    # A fault: one of the case's cleanups fails. The others still run, the latest added first, and the app stops.
    def test_every_cleanup_runs_in_reverse_order_when_one_fails(self) -> None:
        # Fails as a cleanup.
        def fail() -> None:
            raise DriverError("the second window did not close")

        with self.assertRaises(DriverError):
            with self.session() as session:
                session.defer(lambda: self.fake.events.append("first"))
                session.defer(fail)
                session.defer(lambda: self.fake.events.append("third"))

        self.assertEqual(["start", "third", "first", "stop"], self.fake.events)

    # A fault: the app fails to start. The evidence is printed, the processes it started are stopped, and the case never
    # runs.
    def test_a_failed_start_stops_the_app_and_runs_no_case(self) -> None:
        self.fake.app.start_error = DriverError("the app exited during its start")

        with self.assertRaises(DriverError):
            with self.session():
                self.fake.events.append("case")

        self.assertEqual(["start", "read controls", "read window", "stop"], self.fake.events)
        self.assertIn("::error title=plus adds a tab::DriverError: the app exited during its start\n",
            self.output.getvalue())

    # The evidence of a failed case names the picture of the screen, which is taken while the app still runs.
    def test_a_failing_case_on_a_target_with_a_camera_names_its_picture(self) -> None:
        self.fake.target = replace(self.fake.target, camera=FakeCamera(self.fake.events))

        with self.assertRaises(StepFailure):
            with self.session():
                raise StepFailure("add a tab", "2 tabs", "1")

        self.assertEqual(["start", "save picture", "read controls", "read window", "stop"], self.fake.events)
        self.assertIn("Picture of the screen:\nplus adds a tab.png\n", self.output.getvalue())

    # A fault: the program with which Pillow, here a stand-in, takes the picture fails. The evidence names why, and the
    # case's own failure reaches the caller.
    def test_a_picture_that_cannot_be_taken_leaves_the_failure_of_the_case(self) -> None:
        failure = subprocess.CalledProcessError(1, "screencapture")

        with mock.patch.dict(sys.modules, PIL=mock.Mock(**{"ImageGrab.grab.side_effect": failure})):
            camera = importlib.import_module("driver.pillow_camera").PillowCamera(mock.MagicMock())

        self.fake.target = replace(self.fake.target, camera=camera)

        with self.assertRaises(StepFailure), self.session():
            raise StepFailure("add a tab", "2 tabs", "1")

        self.assertRegex(self.output.getvalue(), "Picture of the screen could not be read: .*screencapture")

    # The evidence of a failed case starts with the signs of a frozen app when the target asks for them, or says why the
    # system gives none.
    def test_a_failing_case_on_a_target_that_asks_for_the_signs_of_a_frozen_app_prints_them(self) -> None:
        for signs, printed in (({"return_value": "hung"}, "Signs of a frozen app:\nhung\nControls of the"),
            ({"side_effect": DriverError("no answer")},
            "Signs of a frozen app could not be read: no answer\nControls")):
            with self.subTest(signs=signs):
                self.setUp()
                self.fake.target = replace(self.fake.target, describe_freeze=mock.Mock(**signs))

                with self.assertRaises(StepFailure), self.session():
                    raise StepFailure("add a tab", "2 tabs", "1")

                self.assertIn(printed, self.output.getvalue())

    # The evidence of a case that fails in the middle of a drag holds what the page tells, between the controls before
    # and after it, and what the case still holds. A fault: the page gives no answer, or its state cannot be read for
    # any reason. The evidence says so and goes on without the second controls, and the case's own failure reaches the
    # caller.
    def test_a_failing_case_on_a_target_that_asks_the_page_prints_its_state_between_the_controls(self) -> None:
        again = "Controls of the app window after that:\ndocument"

        for state, printed, reads in (
            ({"return_value": PageAccount("60 frames", True)}, f":\n60 frames\n{again}", 2),
            ({"return_value": PageAccount("no answer", False)}, ":\nno answer\nState of the app window", 1),
            ({"side_effect": TypeError("no len()")},
                " could not be read: TypeError('no len()')\nState of the app window", 1)):
            with self.subTest(state=state):
                self.setUp()
                self.fake.target = replace(self.fake.target, describe_page=mock.Mock(**state))

                with self.assertRaises(StepFailure), self.session() as session:
                    session.actions.press(Point(5, 5))
                    raise StepFailure("add a tab", "2 tabs", "1")

                self.assertEqual(["read controls"] * reads + ["read window"], self.fake.events[3:4 + reads])
                self.assertIn("Input that the case still holds:\nleft\nState of the page by its own script"
                    f"{printed}", self.output.getvalue())

    # A fault: the window holds no control. The read fails, so that an empty tree never passes a check.
    def test_a_window_with_no_control_fails_the_read(self) -> None:
        self.fake.control_reader.root = content()

        with self.session() as session:
            with self.assertRaises(StepFailure) as raised:
                session.read_controls()

        self.assertEqual("read the controls: expected at least one control in the app window; last observed no "
            "control", str(raised.exception))

    # A fault: the controls cannot be read when the case fails. The evidence names why, prints the rest, and the
    # case's own failure reaches the caller.
    def test_evidence_that_cannot_be_read_names_the_error_and_the_failure_still_raises(self) -> None:
        self.fake.control_reader.error = PermissionRefused("Accessibility")

        with self.assertRaises(StepFailure):
            with self.session():
                raise StepFailure("add a tab", "2 tabs", "1")

        printed = self.output.getvalue()
        self.assertIn("Controls of the app window could not be read: the system refused the permission "
            "Accessibility\n", printed)
        self.assertIn("State of the app window:\nWindowState(", printed)
        self.assertIn("Output of app:\nstarted\n", printed)

    # A fault: the driver finds no page when the case fails. The evidence names the failed step, prints the rest, and
    # the case's own failure reaches the caller.
    def test_evidence_whose_read_fails_its_step_leaves_the_failure_of_the_case(self) -> None:
        missing = StepFailure("find the page", "one document", "none")

        with mock.patch.object(self.fake.control_reader, "read_controls", side_effect=missing):
            with self.assertRaisesRegex(StepFailure, "add a tab: expected 2 tabs; last observed 1"):
                with self.session():
                    raise StepFailure("add a tab", "2 tabs", "1")

        self.assertIn("Controls of the app window could not be read: find the page: expected one document; last "
            "observed none\nState of the app window:\n", self.output.getvalue())

    # A fault: the system refuses a permission during a case. The error annotation names the refused permission.
    def test_a_permission_refusal_is_named_in_the_error_annotation(self) -> None:
        with self.assertRaises(PermissionRefused):
            with self.session():
                raise PermissionRefused("Screen Recording")

        self.assertEqual("::error title=plus adds a tab::PermissionRefused: the system refused the permission Screen "
            "Recording", self.output.getvalue().splitlines()[0])

    # The error annotation escapes the characters GitHub reads as the syntax of the annotation.
    def test_the_error_annotation_escapes_what_github_reads_as_its_syntax(self) -> None:
        with self.assertRaises(StepFailure):
            with self.session("tabs: 1, 2"):
                raise StepFailure("zoom", "100%", "a\nb")

        self.assertEqual("::error title=tabs%3A 1%2C 2::StepFailure: zoom: expected 100%25; last observed a%0Ab",
            self.output.getvalue().splitlines()[0])
