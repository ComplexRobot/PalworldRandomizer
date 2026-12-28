# Live tests of the test and the loading of the two game files in the published desktop app, on made-up files: a new
# user, a later version of the game, damaged files, an archive that another program replaces during the loading and the
# end of .NET. live_dotnet.py tests what Setup says while .NET is missing. live_desktop.py runs them.
import json
import sys
import tempfile
import unittest
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import psutil
from PIL import Image, ImageGrab

from cases.locators import Locators
from desktop.app_processes import dotnet_programs
from desktop.desktop_test_case import DesktopTestCase
from desktop.dotnet_program import PROGRAM_ENDED
from desktop.kept_files import FILE_NAMES, MADE_UP_NAMES, keep_game_files, paths_in
from desktop.limits import START_SECONDS, WAIT_SECONDS
from desktop.setup_texts import (EMPTY_TITLE, LOADING, LOADING_FAILED, LOADING_FAILED_TITLE, OLD_MAPPINGS,
    OLD_MAPPINGS_TITLE, PASSED_TITLE, READY, STOPPED, TEST_AGAIN, other_texts)
from driver.app_data import CLOSE_MESSAGE, images_folder, settings_path
from driver.refused_files import GameFileState, refusal_of
from driver.session import Session
from driver.systems import WINDOWS
from made_up_game_files import ASSETS, FILES, GAME_VERSION, LATER_VERSION, PAL_ICON, WEAPON_ICON, made_up_archive
from text_files import ENCODING

# The names of the two files on the disk.
ARCHIVE, MAPPINGS = FILE_NAMES.values()

# The titles of the messages about files that did not pass and about a new version.
REFUSED_TITLE = "The game files did not pass the test"
VERSION_TITLE = "The game has a new version"

# What the message about a new version says, and what a message and Setup say about a damaged file of each kind and
# about one that works.
VERSION_TEXT = "The game now has the version {0}."
ARCHIVE_DAMAGED = f"{ARCHIVE} is damaged or not the game's archive."
MAPPINGS_DAMAGED = f"{MAPPINGS} is damaged or no mapping file."
WORKS = "{0} works."

# The made-up archive that passes the test and fails at the loading, and the table that it lacks, which the error names.
ARCHIVE_WITHOUT_TABLE = "archive_without_cages.pak"
MISSING_TABLE = Path(ASSETS["CapturedCageTable"]).stem

# The made-up archive of a later version of the game.
LATER_ARCHIVE = "archive_later_version.pak"

# So many more Pals that the app still loads the game data when a test has read on Setup that it does.
MANY_PALS = {f"MadeUpPal{number}": {"IsPal": 1, "ZukanIndex": number, "Hp": 70} for number in range(2, 10000)}

# The folder of the files at the first start, whose path the test types, and the one at the next start. The keyboards of
# the systems do not have every letter of the second name.
TYPED_FOLDER = "Game files"
KEPT_FOLDER = "Spiele für 游戏"

# The names of the icon files that the app saves from the made-up archive.
ICONS = {f"{Path(icon).stem}.png"
    for icon in (ASSETS["UnknownIcon"], ASSETS["CommonHumanIcon"], WEAPON_ICON, PAL_ICON)}

# The places across the New tab button, from 0 to 1, at which the ring of a highlighted one lies and at which only its
# background does. A button that is not highlighted has one color at both, also under the pointer.
RING, BACKGROUND = 0.025, 0.15

# The seconds for which no message may come up.
HOLD_SECONDS = 1


# The game data.
class GameDataTests(DesktopTestCase):
    # Makes a folder for the folders with the game files. It lies in the home folder, whose path is short on every
    # system, because the test types the paths of the files.
    def setUp(self) -> None:
        super().setUp()
        folder = tempfile.TemporaryDirectory(dir=Path.home(), ignore_cleanup_errors=True)
        self.folder = Path(self.enterContext(folder)).resolve()

    # Lets the app start as for a new user, without files and icons and without the folder of the settings. Returns the
    # folder with the two files that the user is going to choose.
    def prepare_new_user(self) -> Path:
        self.remove_folder(images_folder())
        folder = self.folder / TYPED_FOLDER
        keep_game_files(folder)
        self.remove_folder(settings_path().parent)
        return folder

    # Moves the files to another folder, and changes their paths in the settings of the app alone.
    def move_files(self, before: Path, after: Path) -> None:
        before.rename(after)
        settings = json.loads(settings_path().read_text(ENCODING))
        self.assertEqual(paths_in(before), {name: settings.get(name) for name in FILE_NAMES})
        self.assertEqual(GAME_VERSION, settings["GameVersion"])
        settings.update(paths_in(after))
        settings_path().write_text(json.dumps(settings), ENCODING)

    # Puts the made-up file in the place of the one at the path in one step, as another program does.
    def replace_file(self, path: Path, made_up_name: str) -> None:
        draft = self.folder / made_up_name
        draft.write_bytes(FILES[made_up_name]())
        draft.replace(path)

    # The .NET program of the running app.
    def dotnet_program(self) -> psutil.Process:
        program, = dotnet_programs(psutil.Process(self.target.app.process_id))
        return program

    # Tests the files again, and freezes the .NET program for the block while it loads the game data and has the archive
    # open.
    @contextmanager
    def frozen_loading(self, session: Session, archive: Path) -> Iterator[None]:
        from windows import win32

        program = self.dotnet_program()
        self.try_again(session)
        self.wait_for_setup(session, "test the files again", START_SECONDS, LOADING)
        program.suspend()

        try:
            self.assertTrue(win32.is_open(archive), "The loading ended before the test froze it.")
            yield
        finally:
            program.resume()

    # Closes the messages and tests the files again.
    def try_again(self, session: Session) -> None:
        self.close_messages(session)
        session.actions.click(Locators(session.read_controls()).button(TEST_AGAIN).bounds.center)

    # Waits until the New tab button is highlighted or no longer is.
    def wait_for_highlight(self, session: Session, step: str, highlighted: bool) -> None:
        session.waits.wait_until(step, f"a New tab button that is {'' if highlighted else 'not '}highlighted",
            lambda: is_ringed(plus_picture(session)), lambda ringed: ringed == highlighted, WAIT_SECONDS)

    # Requires exactly the icons of the made-up game in the folder of the app, each a whole PNG file.
    def check_icons(self) -> None:
        files = [path for path in images_folder().rglob("*") if path.is_file()]
        self.assertEqual(sorted(ICONS), sorted(path.name for path in files))

        for path in files:
            with Image.open(path) as icon:
                self.assertEqual("PNG", icon.format)
                icon.load()

    # A new user types the paths of both files. One message says that they work, Setup says that the data is loaded, the
    # New tab button is highlighted, and the icons are saved. An archive whose loading fails ends the highlight, and the
    # first one brings it back until the click on the button. The next start opens the New Tab page and loads the data
    # without a message, from a folder with letters of other languages. While the app stays open, another program
    # replaces the archive by that of a later version, the mapping file by a damaged and an old one, and the archive by
    # a damaged one. At last the .NET program ends.
    def test_the_app_loads_the_files_and_follows_their_changes(self) -> None:
        typed_folder = self.prepare_new_user()

        with self.session() as session:
            self.check_first_files(session, typed_folder)

        folder = self.folder / KEPT_FOLDER
        self.move_files(typed_folder, folder)

        step = "start with the files"

        with self.session() as session:
            self.wait_for_ui(session)
            self.open_settings_page(session)
            self.wait_for_setup(session, step, START_SECONDS, READY.format(GAME_VERSION))
            session.waits.hold(step, "no message",
                lambda: other_texts(session.read_controls()).count(CLOSE_MESSAGE), lambda count: count == 0,
                HOLD_SECONDS)
            self.check_changes(session, folder)
            self.check_program_end(session)

    # Another program can replace the archive while the app loads the game data from it. It removes the file and gives
    # its name to that of a later version. The app goes on with the archive that it opened, and loads the later one when
    # it tests the files again.
    @unittest.skipUnless(sys.platform == WINDOWS, "Only Windows can keep a program from removing an open file.")
    def test_another_program_replaces_the_archive_during_the_loading(self) -> None:
        step = "replace the archive during the loading"
        folder = self.folder / TYPED_FOLDER
        keep_game_files(folder)
        archive = folder / ARCHIVE
        archive.write_bytes(made_up_archive(later_pals=MANY_PALS))

        with self.session() as session:
            self.wait_for_ui(session)
            self.open_settings_page(session)
            self.wait_for_setup(session, "start with many Pals", START_SECONDS, READY.format(GAME_VERSION))

            with self.frozen_loading(session, archive):
                archive.unlink()
                self.replace_file(archive, LATER_ARCHIVE)

            self.wait_for_setup(session, step, START_SECONDS, READY.format(GAME_VERSION))
            self.wait_for_messages(session, step, (PASSED_TITLE,))
            self.try_again(session)
            self.wait_for_setup(session, "test the later archive", START_SECONDS, READY.format(LATER_VERSION))

    # Chooses both files in the folder as a new user, and checks what the app shows and saves.
    def check_first_files(self, session: Session, folder: Path) -> None:
        start, click = "start without files", "click the New tab button"
        self.wait_for_shown(session)
        self.wait_for_messages(session, start, (EMPTY_TITLE.format(ARCHIVE), EMPTY_TITLE.format(MAPPINGS)))
        self.close_messages(session)
        self.wait_for_highlight(session, start, False)
        self.enter_path(session, ARCHIVE, str(folder / ARCHIVE))
        self.enter_path(session, MAPPINGS, str(folder / MAPPINGS))
        self.check_new_files(session, "type both paths")
        self.check_icons()
        self.check_failed_loading(session, folder)
        self.enter_path(session, ARCHIVE, str(folder / ARCHIVE))
        self.check_new_files(session, "type the path of the first archive again")
        session.actions.click(Locators(session.read_controls()).strip().plus.bounds.center)
        self.wait_for_tab_count(session, click, 2)
        self.wait_for_highlight(session, click, False)

    # Requires a message, Setup and the New tab button to tell that the files that the user chose work.
    def check_new_files(self, session: Session, step: str) -> None:
        self.wait_for_messages(session, step, (PASSED_TITLE,))
        self.wait_for_setup(session, step, START_SECONDS, READY.format(GAME_VERSION))
        self.wait_for_highlight(session, step, True)

    # Replaces the archive in its box by one in the folder whose loading fails, while the New tab button is highlighted.
    # Requires the app to tell of the failure and the button to lose the highlight, and closes the message.
    def check_failed_loading(self, session: Session, folder: Path) -> None:
        step = "replace the archive by one whose loading fails"
        self.replace_file(folder / ARCHIVE_WITHOUT_TABLE, ARCHIVE_WITHOUT_TABLE)
        self.close_messages(session)
        session.waits.expect_error(MISSING_TABLE)
        self.enter_path(session, ARCHIVE, str(folder / ARCHIVE_WITHOUT_TABLE))
        self.check_failure(session, step, LOADING_FAILED_TITLE, LOADING_FAILED)
        self.wait_for_highlight(session, step, False)
        self.close_messages(session)

    # Replaces the files in the folder while the app shows Setup, and tests them again after each time.
    def check_changes(self, session: Session, folder: Path) -> None:
        step = "replace the archive"
        self.replace_file(folder / ARCHIVE, LATER_ARCHIVE)
        self.try_again(session)
        self.wait_for_messages(session, step, (PASSED_TITLE, VERSION_TITLE), VERSION_TEXT.format(LATER_VERSION))
        self.wait_for_setup(session, step, START_SECONDS, READY.format(LATER_VERSION))
        self.replace_file(folder / MAPPINGS, "mappings_damaged.usmap")
        self.check_refusal(session, "damage the mapping file",
            refusal_of(GameFileState.PASSED, GameFileState.UNREADABLE), REFUSED_TITLE, WORKS.format(ARCHIVE),
            MAPPINGS_DAMAGED)
        self.replace_file(folder / MAPPINGS, "mappings_old.usmap")
        self.check_refusal(session, "replace the mapping file by an old one",
            refusal_of(GameFileState.PASSED, GameFileState.OUT_OF_DATE), OLD_MAPPINGS_TITLE, OLD_MAPPINGS)
        self.replace_file(folder / MAPPINGS, MADE_UP_NAMES["Mappings"])
        self.replace_file(folder / ARCHIVE, "archive_cut_short.pak")
        self.check_refusal(session, "damage the archive",
            refusal_of(GameFileState.UNREADABLE, GameFileState.NOT_TESTED), REFUSED_TITLE, ARCHIVE_DAMAGED)

    # Tests the files again, and requires the app to tell of the file at fault, with the error in the error log.
    def check_refusal(self, session: Session, step: str, error: str, title: str, *texts: str) -> None:
        session.waits.expect_error(error)
        self.try_again(session)
        self.check_failure(session, step, title, *texts)

    # Requires Setup and one message with the title to say the texts, and one entry of the error log to hold the error
    # that the session expects.
    def check_failure(self, session: Session, step: str, title: str, *texts: str) -> None:
        self.wait_for_setup(session, step, START_SECONDS, *texts)
        self.wait_for_messages(session, step, (title,), *texts)
        session.waits.wait_for_expected_errors(step, WAIT_SECONDS)

    # Ends the .NET program, and requires Setup to say that .NET has stopped.
    def check_program_end(self, session: Session) -> None:
        step = "end the .NET program"
        session.waits.expect_error(PROGRAM_ENDED)
        self.dotnet_program().kill()
        self.wait_for_setup(session, step, START_SECONDS, STOPPED)
        session.waits.wait_for_expected_errors(step, WAIT_SECONDS)


# A picture of the New tab button as the screen shows it.
def plus_picture(session: Session) -> Image.Image:
    bounds = Locators(session.read_controls()).strip().plus.bounds
    left, top = round(bounds.left), round(bounds.top)
    return ImageGrab.grab((left, top, left + round(bounds.width), top + round(bounds.height)))


# Whether the button in the picture has a ring in another color than its background.
def is_ringed(picture: Image.Image) -> bool:
    ring, background = (picture.convert("RGB").getpixel((int(picture.width * place), picture.height // 2))
        for place in (RING, BACKGROUND))
    return ring != background
