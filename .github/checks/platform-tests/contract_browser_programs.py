# Contract tests of the commands that start the browsers.
import unittest
from pathlib import Path

from browsers.browser_programs import BROWSER_PROGRAMS, with_blocked_storage
from cases.browser import Browser

FEATURES_OFF = "--disable-features="
ADDRESSES = ("about:blank", "http://127.0.0.1:8000/")


# The commands of all browsers.
class CommandTests(unittest.TestCase):
    # One command opens every address, in the order given.
    def test_a_command_ends_with_every_address(self) -> None:
        for browser, program in BROWSER_PROGRAMS.items():
            with self.subTest(browser):
                command = program(Path("browser")).command(Path("profile"), *ADDRESSES)

                self.assertEqual(ADDRESSES, command[-len(ADDRESSES):])


# The command of Chrome.
class ChromeCommandTests(unittest.TestCase):
    # Chrome takes the ports of its connections in turn, since Windows refuses some of the connections with a random
    # port. One argument alone turns features off, because Chrome reads only the last one.
    def test_chrome_asks_windows_for_no_random_port(self) -> None:
        command = BROWSER_PROGRAMS[Browser.CHROME](Path("chrome")).command(Path("profile"), "about:blank")
        off, = (argument.removeprefix(FEATURES_OFF) for argument in command if argument.startswith(FEATURES_OFF))

        self.assertIn("TcpPortRandomizationWin", off.split(","))


# The profiles that block the storage.
class BlockedStorageTests(unittest.TestCase):
    # Each browser keeps every file and every line of its usual profile and gets the preference beside them.
    def test_a_profile_that_blocks_the_storage_keeps_the_usual_settings(self) -> None:
        for browser, preference in ((Browser.CHROME, '"cookies": 2'), (Browser.FIREFOX, 'cookieBehavior", 2')):
            with self.subTest(browser=browser):
                usual = BROWSER_PROGRAMS[browser](Path("browser")).settings_files
                blocked = with_blocked_storage(browser, Path("browser")).settings_files

                self.assertNotIn(preference, "".join(usual.values()))
                self.assertIn(preference, "".join(blocked.values()))
                self.assertTrue(all(blocked[name].startswith(text) for name, text in usual.items()))
