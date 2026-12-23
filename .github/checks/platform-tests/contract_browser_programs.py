# Contract tests of the commands that start the browsers.
import unittest
from pathlib import Path

from browsers.browser_programs import BROWSER_PROGRAMS
from cases.browser import Browser

FEATURES_OFF = "--disable-features="


# The command of Chrome.
class ChromeCommandTests(unittest.TestCase):
    # Chrome takes the ports of its connections in turn, since Windows refuses some of the connections with a random
    # port. One argument alone turns features off, because Chrome reads only the last one.
    def test_chrome_asks_windows_for_no_random_port(self) -> None:
        command = BROWSER_PROGRAMS[Browser.CHROME](Path("chrome")).command(Path("profile"), "about:blank")
        off, = (argument.removeprefix(FEATURES_OFF) for argument in command if argument.startswith(FEATURES_OFF))

        self.assertIn("TcpPortRandomizationWin", off.split(","))
