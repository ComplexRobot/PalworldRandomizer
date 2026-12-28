# Contract tests of how the live tests wait on Linux until the next press after a drag of the window can reach the app.
# They run on every system, on stand-ins for the mouse, the page and the window.
import unittest
from types import SimpleNamespace

from desktop.limits import WAIT_SECONDS
from desktop.linux_frame import LinuxFrame
from driver.control import Control
from driver.rectangle import Rectangle
from driver.role import Role
from driver.step_failure import StepFailure
from driver.synchronizer import POLL_SECONDS, Synchronizer
from driver.transient_error import TransientError
from fakes.controls import APP_WINDOW, content
from fakes.fake_target import FakeTarget

STEP = "drag 1, the edges 0, -1 by -20, -20"

# The place and size of the page before the drag.
BEFORE = Rectangle(40, 60, 900, 580)

# When a slow window manager gives the mouse back and a slow app catches up, in seconds after the drag.
LATE_SECONDS = 1.5


# The wait after a drag of the window to APP_WINDOW.
class LinuxFrameTests(unittest.TestCase):
    # Builds the frame of a running app whose window manager holds the mouse until free_at and whose page has its new
    # place and size from laid_out_at on.
    def setUp(self) -> None:
        self.fake = FakeTarget()
        self.fake.app.start()
        self.free_at = 0.0
        self.laid_out_at = 0.0
        self.session = SimpleNamespace(read_controls=self.read_controls, waits=Synchronizer(self.fake.clock,
            self.fake.app), read_window=self.fake.window_reader.read_window)
        self.frame = LinuxFrame(lambda: APP_WINDOW, lambda: self.fake.clock.now() < self.free_at)

    # The window with its page, which is higher than the window.
    def read_controls(self) -> Control:
        self.assertGreaterEqual(self.fake.clock.now(), self.free_at, "The page was read while the mouse was held.")
        view = APP_WINDOW if self.fake.clock.now() >= self.laid_out_at else BEFORE
        page = Control(Role.DOCUMENT, "", Rectangle(view.left, view.top, view.width, 2 * view.height))
        return Control(Role.OTHER, "", APP_WINDOW, children=(Control(Role.OTHER, "", view, children=(page,)),))

    # The controls once the time has come, before which the app gives no answer.
    def answer_from(self, seconds: float) -> Control:
        if self.fake.clock.now() < seconds:
            raise TransientError("the app gave no answer")

        return self.read_controls()

    # Requires the wait to end as soon as the time has come.
    def check_wait_until(self, seconds: float) -> None:
        self.frame.wait_for_press(self.session, STEP)

        self.assertGreaterEqual(self.fake.clock.now(), seconds)
        self.assertLess(self.fake.clock.now(), seconds + 2 * POLL_SECONDS)

    # Requires the step to fail at its limit with the words.
    def check_failure(self, expected: str, observed: str) -> None:
        with self.assertRaises(StepFailure) as raised:
            self.frame.wait_for_press(self.session, STEP)

        self.assertEqual(f"{STEP}: expected {expected} within {WAIT_SECONDS} seconds; last observed {observed}",
            f"{raised.exception}")

    # The mouse is free and the page has its new size. The test goes on at once.
    def test_a_free_mouse_over_a_page_of_the_new_size_needs_no_wait(self) -> None:
        self.frame.wait_for_press(self.session, STEP)

        self.assertEqual(0, self.fake.clock.now())

    # The window manager gives the mouse back late. The test goes on only then.
    def test_the_test_waits_while_the_mouse_is_held(self) -> None:
        self.free_at = LATE_SECONDS

        self.check_wait_until(LATE_SECONDS)

    # The page gets its new size late, or the app gives no answer until then. The test goes on only then.
    def test_the_test_waits_for_the_page(self) -> None:
        self.laid_out_at = LATE_SECONDS
        self.check_wait_until(LATE_SECONDS)

        silent_until = self.fake.clock.now() + LATE_SECONDS
        self.session.read_controls = lambda: self.answer_from(silent_until)
        self.check_wait_until(silent_until)

    # A fault: the window manager never gives the mouse back. The step says so.
    def test_a_mouse_that_stays_held_fails_the_step(self) -> None:
        self.free_at = 2 * WAIT_SECONDS

        self.check_failure("the mouse free for the next press", "'held by a program'")

    # A fault: the page keeps its old size. The step names both sizes.
    def test_a_page_that_keeps_its_size_fails_the_step(self) -> None:
        self.laid_out_at = 2 * WAIT_SECONDS

        self.check_failure("the page at the place and size of the window", f"({BEFORE}, {APP_WINDOW})")

    # A fault: the window holds no page. The step says so.
    def test_a_window_without_a_page_fails_the_step(self) -> None:
        self.session.read_controls = content

        self.check_failure("the page at the place and size of the window", "none")
