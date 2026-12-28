# The check of the lists of the areas and the characters that .NET hands the page with the end of a loading, for
# browser_subpath.py: their contents with the made-up files of made_up_game_files.py, and how long the page stands still
# for lists as long as those of the real game.
from browser_app import SHOWN_PAGE
from browser_dates import press_in_view
from browser_files import ARCHIVE, drop_on
from browser_game_data import check_status, drop_pair, made_up_folder, start_without_files
from browsers.loaded_game_data import ICON_NAMES, ready
from browsers.start_limits import LOAD_SECONDS
from desktop.told_game import EXPECTED_FACTS, EXPECTED_NAMES, TOLD_FACTS, TOLD_GAMES, TOLD_NAMES
from made_up_game_files import large_archive

# The key and the short name of each area of the made-up archive, in the order of the short names.
AREAS = [["Cage:MadeUpField", "Cage:MadeUpField"], ["BP_PalSpawner_Sheets_green_A.uasset", "green_A"],
    ["bp_palmapobjectspawner_palegg_madeup.uasset", "palegg_madeup"]]
TOLD_AREAS = f"{TOLD_GAMES}.at(-1).lists.Areas.map(area => [area.Key, area.Name])"

# Whether the database of the page has the icon of every character.
HAVE_ICONS = f"{TOLD_GAMES}.at(-1).lists.Characters.every(({{ Icon: icon }}) => {ICON_NAMES}.includes(icon))"

# The number of areas and of characters of the real game.
AREA_COUNT = 400
CHARACTER_COUNT = 1186
COUNTS = f"(lists => [lists.Areas.length, lists.Characters.length])({TOLD_GAMES}.at(-1).lists)"

# The milliseconds for which the page may stand still, and how many loadings the check measures. The best of them
# counts, because the machine can be busy with others.
MOST_MILLISECONDS = 50
LOADINGS = 3
PAUSES = f"{TOLD_GAMES}.slice(1).map(game => game.pause)"

# The button that tests the files again.
TEST_AGAIN_BUTTON = f"{SHOWN_PAGE}.querySelector('.files-status button:last-of-type')"


# Waits until the page has worked on as many messages about a loaded game as the count says.
def wait_for_games(page, count):
    page.wait_for(f"{TOLD_GAMES}.length", count, LOAD_SECONDS)


# Checks the lists of the made-up archive, and then those of one that is as long as the real game, which the page loads
# several times. The page ran RECORD_GAMES.
def check_game_lists(page, results):
    start_without_files(page)

    with made_up_folder() as folder:
        drop_pair(page, folder)
        check_status(page, results, "Setup with the lists of the game", ready())
        wait_for_games(page, 1)
        results.check_value(page, "Names of the characters in three languages", TOLD_NAMES, EXPECTED_NAMES)
        results.check_value(page, "Words, element types and levels of the game", TOLD_FACTS, EXPECTED_FACTS)
        results.check_value(page, "Keys and short names of the areas", TOLD_AREAS, AREAS)
        results.check_value(page, "Icons of the characters in the database", HAVE_ICONS, True)
        (folder / ARCHIVE).write_bytes(large_archive(AREA_COUNT, CHARACTER_COUNT))
        drop_on(page, ARCHIVE, folder / ARCHIVE)
        wait_for_games(page, 2)
        results.check_value(page, "Areas and characters of a game as large as the real one", COUNTS,
            [AREA_COUNT, CHARACTER_COUNT])

        for count in range(3, 2 + LOADINGS):
            press_in_view(page, TEST_AGAIN_BUTTON, page.click_element)
            wait_for_games(page, count)

        pauses = page.value(PAUSES)
        results.check("Page usable while long lists arrive", 0 < min(pauses) < MOST_MILLISECONDS,
            f"the page stood still for {[round(pause) for pause in pauses]} ms, expected one below {MOST_MILLISECONDS}")
