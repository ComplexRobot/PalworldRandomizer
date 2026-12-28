# Live test of the published desktop app in a contrast theme of Windows. live_desktop.py runs it.
from cases.contrast_marks import FILES_NEEDED, wait_for_marks
from desktop.desktop_test_case import DesktopTestCase
from desktop.limits import WAIT_SECONDS
from desktop.setup_texts import CHOOSE
from driver.app_data import settings_path
from live_game_files import NAMES
from windows.contrast_theme import contrast_theme


# The contrast theme. ContrastChecks tests all marks of Setup in Chrome, which draws the page with the same engine.
class ContrastThemeTests(DesktopTestCase):
    # The theme reaches the page of the app: without files, a line in a color of the theme surrounds both boxes.
    def test_the_contrast_theme_reaches_the_page(self) -> None:
        self.remove_folder(settings_path().parent)

        with contrast_theme(self.clock) as highlight, self.session() as session:
            self.wait_for_shown(session)
            wait_for_marks(session, "start without files", tuple(f"{CHOOSE} {name}" for name in NAMES), highlight,
                FILES_NEEDED, WAIT_SECONDS)
            # An app that ends while it first writes its .NET program leaves a part of it for the later tests (#588).
            self.wait_for_answer(session, "start the .NET program", WAIT_SECONDS)
