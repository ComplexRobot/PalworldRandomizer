# Serves the published browser app from .publish/Browser/wwwroot under the subpath /PalworldRandomizer/ of web servers
# on 127.0.0.1, which browser_servers.py starts, and runs the cases of cases_of in headless Chromium, each in a browser
# context of its own. The file of each case says at its top what the case checks. .NET runs on the page of each case at
# its end, unless the case prevents that. One more page with a running .NET stays open during all cases, so that an
# error or a request that comes minutes after a start counts too. Then every request that reached a server or left a
# page lies under the subpath, and no page but those of a file that does not load or of a .NET that does not start or
# ends during its work threw an uncaught error.
# A step of a case that does not come about, such as a click on a button that does not show, ends that case and fails it
# by its name. The other cases still run.
# Runs with .github/checks/platform-tests on PYTHONPATH, whose packages it imports.
# Prints each check by name with what it found, saves the screenshots that the cases take and one of the page of each
# failed case to $RUNNER_TEMP/browser-screenshots, and when a check failed, prints Chromium's logs and exits 1.
import json
import os
import sys
import time
from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass
from functools import partial

from browser_app import ERROR_LOG, TOASTS
from browser_borders import check_borders
from browser_categories import check_categories
from browser_category_keys import check_category_keys
from browser_chromium import TEMP, Chromium, user_data
from browser_devtools_error import DevToolsError
from browser_docked_contents import check_docked_contents
from browser_docked_history import check_docked_history
from browser_docked_tabs import check_docked_tabs, check_docked_tabs_by_finger
from browser_docking_sizes import check_docking_sizes
from browser_docking_together import check_docking_together
from browser_dotnet_main import MAIN_ENDED, RECORD_MAIN
from browser_drag_contents import check_dragged_contents, check_dragged_parts
from browser_drag_slips import check_panel_slips, check_swipe_from_tab
from browser_early_start import COUNT_STARTED_THREADS, check_early_start
from browser_failed_ui import check_failed_ui
from browser_files import NAME_IPAD, WITHOUT_HANDLES, check_files, check_ipad_dialog, check_unkept_files
from browser_first_start import RECORD_SPLASH_CLOSE, REFUSE_SETTINGS_WRITES, check_first_start
from browser_game_data import (ASK_OFTEN, BLOCK_DATABASE, DOTNET_ENDS, END_START, HOLD_ICONS, RECORD_TOLD, WINDOW_SIZES,
    check_blocked_database, check_ended_dotnet, check_ended_start, check_first_loading, check_full_database,
    check_long_loading, check_newest_files, check_other_files, check_stopped_files, check_updated_game,
    check_waiting_files)
from browser_game_files import check_game_files
from browser_game_lists import check_game_lists
from browser_history import check_history
from browser_kept_contents import check_kept_contents
from browser_kept_focus import check_kept_focus
from browser_languages import check_languages
from browser_late_load import HOLD_LOAD_MESSAGES, check_late_load
from browser_least_panels import check_least_panels
from browser_game_note import check_game_note
from browser_long_descriptions import check_long_descriptions
from browser_long_lists import check_long_lists
from browser_many_tabs import check_many_tabs
from browser_member_filters import check_member_filters
from browser_member_lists import check_member_lists
from browser_member_texts import check_member_texts
from browser_menu import check_menu
from browser_moved_borders import check_moved_borders
from browser_own_strips import check_own_strips
from browser_page import Page
from browser_page_border_contents import check_page_border_contents
from browser_page_borders import check_page_borders
from browser_pages import CHANGE_TITLE, check_pages
from browser_panel_menu_place import check_panel_menu_place
from browser_panel_moves import check_panel_moves
from browser_panels import check_panels, check_panels_by_finger
from browser_phone import check_phone
from browser_randomizer_categories import check_randomizer_categories
from browser_randomizer_contrast import check_randomizer_contrast
from browser_randomizer_disabled import check_randomizer_disabled
from browser_randomizer_keyboard import check_randomizer_keyboard
from browser_randomizer_names import check_randomizer_names
from browser_randomizer_sizes import check_randomizer_phone, check_randomizer_sizes
from browser_randomizer_touch import check_randomizer_touch
from browser_randomizer_typing import check_randomizer_typing
from browser_resting_borders import check_resting_borders
from browser_results import Results
from browser_scrolled_parts import check_scrolled_parts
from browser_second_clicks import check_double_click, check_double_tap
from browser_servers import UI_FILES, Servers
from browser_settings_panels import check_settings_panels
from browser_small_text import check_small_text
from browser_starts import (COUNT_REFUSED_WRITES, FAILED_DOWNLOAD, FAILED_WORKER_TOAST, HOLD_LONG_TIMERS,
    NO_MEMORY_TOAST, RECORD_LOADS, REFUSED_MEMORY, check_blocked_storage, check_failed_dotnet,
    check_failed_registration, check_full_storage, check_reload_limit, check_user_reloads, check_without_dotnet,
    refuse_memory)
from browser_steady_boxes import check_steady_boxes
from browser_strip import check_strip
from browser_subpages import check_all_subpages
from browser_tab_drag import check_tab_drag
from browser_text_size import check_text_size
from browser_tile_elements import check_tile_elements
from browser_toast_scrolling import check_toast_scrolling
from browsers.browser_programs import CHROME_BLOCKED_STORAGE
from browsers.faulty_dotnet_handler import DOTNET_SCRIPT
from browsers.page_toasts import MISSING_TITLE, NOT_LOADED_TOAST
from browsers.planted_files import PLANT_PATH
from browsers.publication_handler import SUBPATH
from browsers.publication_server import PublicationServer
from browsers.start_limits import DOTNET_SECONDS, START_SECONDS
from browsers.told_game import RECORD_GAMES
from driver.step_failure import StepFailure
from text_files import ENCODING

# The path of a first visit, on which the browser remembers no game file.
FIRST_VISIT = ""

# The cause of the cases in which the server refuses the script that starts .NET.
MISSING_SCRIPT = "a missing script of .NET"

# The errors with which a page does not come about or does not go on.
PAGE_ERRORS = (DevToolsError, StepFailure, TimeoutError, EOFError)


# A case: its name, the function that checks its page and adds to the results, the browser and the server of the page,
# the script that runs before every document of the page, if any, and the path below the address of the server at which
# the visit begins. That is the page that has the browser remember both game files, or FIRST_VISIT.
# runs_dotnet tells whether .NET has to run on the page at the end of the case.
@dataclass(frozen=True)
class Case:
    name: str
    check: Callable[[Page, Results], None]
    chromium: Chromium
    server: PublicationServer
    script: str | None = None
    path: str = PLANT_PATH
    runs_dotnet: bool = True


# A case whose check puts contents into its page, which only the page of servers.reported takes.
def contents_case(name, check, chromium, servers):
    return Case(name, partial(check, servers.reported.contents), chromium, servers.reported.server)


# The cases of the first start, of the tabs, docked ones too, and of the panels in a page, in their order.
def tab_and_panel_cases(chromium, servers):
    return [
        Case("Start case", check_first_start, chromium, servers.app, REFUSE_SETTINGS_WRITES + RECORD_SPLASH_CLOSE),
        Case("Tab strip case", check_strip, chromium, servers.app),
        Case("Tab drag case", check_tab_drag, chromium, servers.app),
        contents_case("Dragged contents case", check_dragged_contents, chromium, servers),
        Case("Dragged parts case", check_dragged_parts, chromium, servers.app),
        Case("Swipe from a tab case", check_swipe_from_tab, chromium, servers.app),
        Case("Tab menu case", check_menu, chromium, servers.app),
        Case("Docked tabs case", check_docked_tabs, chromium, servers.app),
        Case("Docked tabs by finger case", check_docked_tabs_by_finger, chromium, servers.app),
        contents_case("Docked contents case", check_docked_contents, chromium, servers),
        Case("Many tabs case", check_many_tabs, chromium, servers.app),
        Case("Pages case", check_pages, chromium, servers.app, CHANGE_TITLE),
        contents_case("Kept contents case", check_kept_contents, chromium, servers),
        Case("Kept focus case", check_kept_focus, chromium, servers.app),
        Case("Scrolled parts case", check_scrolled_parts, chromium, servers.app),
        Case("Panel moves case", check_panel_moves, chromium, servers.app),
        Case("Panel slips case", check_panel_slips, chromium, servers.app),
        Case("Own strips case", check_own_strips, chromium, servers.app),
        Case("Moved borders case", check_moved_borders, chromium, servers.app),
        Case("Panels case", check_panels, chromium, servers.app),
        Case("Panels by finger case", check_panels_by_finger, chromium, servers.app),
        Case("Least panels case", check_least_panels, chromium, servers.app),
        Case("Panel menu place case", check_panel_menu_place, chromium, servers.app),
        Case("Categories case", check_categories, chromium, servers.app),
        Case("Category keys case", check_category_keys, chromium, servers.app),
        Case("Double-click case", check_double_click, chromium, servers.app),
        Case("Double tap case", check_double_tap, chromium, servers.app),
        Case("Borders case", check_borders, chromium, servers.app),
        Case("Page borders case", check_page_borders, chromium, servers.app),
        Case("Resting borders case", check_resting_borders, chromium, servers.app),
        contents_case("Page border contents case", check_page_border_contents, chromium, servers),
        contents_case("Docking sizes case", check_docking_sizes, chromium, servers),
        Case("Docked history case", check_docked_history, chromium, servers.app),
        Case("Settings panels case", check_settings_panels, chromium, servers.app),
        Case("Subpages case", check_all_subpages, chromium, servers.app),
        contents_case("Docking together case", check_docking_together, chromium, servers),
    ]


# The cases of the Randomizer Settings page, in their order.
def randomizer_cases(chromium, servers):
    return [
        Case("Randomizer categories case", check_randomizer_categories, chromium, servers.app),
        Case("Randomizer touch case", check_randomizer_touch, chromium, servers.app),
        Case("Randomizer typing case", check_randomizer_typing, chromium, servers.app),
        Case("Randomizer sizes case", check_randomizer_sizes, chromium, servers.app),
        Case("Randomizer phone case", check_randomizer_phone, chromium, servers.app),
        Case("Randomizer contrast case", check_randomizer_contrast, chromium, servers.app),
        Case("Randomizer disabled case", check_randomizer_disabled, chromium, servers.app),
        Case("Randomizer keyboard case", check_randomizer_keyboard, chromium, servers.app),
        Case("Randomizer names case", check_randomizer_names, chromium, servers.app),
        Case("Long descriptions case", check_long_descriptions, chromium, servers.app),
    ]


# The cases in their order, in Chromium, in the failing one, whose pages meet the uncaught error of a file that does not
# load or of a .NET that does not start or ends during its work, or in the one that blocks the storage of every site.
def cases_of(chromium, failing_chromium, blocked_chromium, servers):
    return [
        *tab_and_panel_cases(chromium, servers),
        *randomizer_cases(chromium, servers),
        Case("Start without .NET", partial(check_without_dotnet, servers.held_dotnet_at_start), chromium,
            servers.held_dotnet_at_start, HOLD_LONG_TIMERS),
        Case("Late load message case", check_late_load, chromium, servers.app, HOLD_LOAD_MESSAGES),
        Case("Early start case", partial(check_early_start, servers.held_assembly), chromium, servers.held_assembly,
            COUNT_STARTED_THREADS),
        Case("Failed .NET case", partial(check_failed_dotnet, MISSING_SCRIPT, DOTNET_SCRIPT, 1,
            NOT_LOADED_TOAST), failing_chromium, servers.refused_dotnet, runs_dotnet=False),
        Case("Failed assembly case", partial(check_failed_dotnet, "a missing assembly", FAILED_DOWNLOAD, 2,
            NOT_LOADED_TOAST), failing_chromium, servers.refused_assembly, runs_dotnet=False),
        *(Case(f"Refused memory case of {browser}", partial(check_failed_dotnet, f"memory refused as in {browser}",
            "memory", 1, NO_MEMORY_TOAST), failing_chromium, servers.app, refuse_memory(message), runs_dotnet=False)
            for browser, message in REFUSED_MEMORY.items()),
        *(Case(f"Failed {name} case", partial(check_failed_ui, name), failing_chromium, servers.refused_ui[name],
            runs_dotnet=False) for name in UI_FILES),
        Case("Languages case", check_languages, chromium, servers.app),
        Case("Text size case", check_text_size, chromium, servers.app),
        Case("Small text case", check_small_text, chromium, servers.app),
        Case("Toast scrolling case", check_toast_scrolling, chromium, servers.app),
        Case("Phone case", check_phone, chromium, servers.app),
        Case("Steady boxes case, one button", partial(check_steady_boxes, "one button"), chromium, servers.app,
            WITHOUT_HANDLES),
        Case("Steady boxes case, two buttons", partial(check_steady_boxes, "two buttons"), chromium, servers.app),
        Case("History case", check_history, chromium, servers.app),
        Case("User reload case", check_user_reloads, chromium, servers.app, RECORD_LOADS),
        Case("Full storage case", check_full_storage, chromium, servers.app, COUNT_REFUSED_WRITES),
        Case("Reload limit case", check_reload_limit, chromium, servers.idle_worker, RECORD_LOADS,
            runs_dotnet=False),
        Case("Failed registration case", check_failed_registration, chromium, servers.without_worker,
            runs_dotnet=False),
        Case("Blocked storage case", check_blocked_storage, blocked_chromium, servers.app, runs_dotnet=False),
        Case("Chosen game files case", check_files, chromium, servers.app, path=FIRST_VISIT),
        Case("Unkept game files case", check_unkept_files, chromium, servers.app, WITHOUT_HANDLES, path=FIRST_VISIT),
        Case("iPad dialog case", check_ipad_dialog, chromium, servers.app, WITHOUT_HANDLES + NAME_IPAD,
            path=FIRST_VISIT),
        *game_data_cases(chromium, failing_chromium, servers),
    ]


# The cases of the test and the loading of the game files and of the lists of areas and characters, on a first visit
# each.
def game_data_cases(chromium, failing_chromium, servers):
    return [
        Case("First loading case", check_first_loading, chromium, servers.app, RECORD_TOLD, path=FIRST_VISIT),
        *(Case(f"Newest files case, {window}", partial(check_newest_files, window), chromium, servers.app,
            RECORD_TOLD + HOLD_ICONS, path=FIRST_VISIT) for window in WINDOW_SIZES),
        Case("Other files case", check_other_files, chromium, servers.app, RECORD_TOLD, path=FIRST_VISIT),
        Case("Updated game case", check_updated_game, chromium, servers.app, RECORD_TOLD, path=FIRST_VISIT),
        Case("Waiting files case", partial(check_waiting_files, servers.held_dotnet_with_files), chromium,
            servers.held_dotnet_with_files, RECORD_TOLD, path=FIRST_VISIT),
        Case("Stopped files case", partial(check_stopped_files, MISSING_SCRIPT, NOT_LOADED_TOAST),
            failing_chromium, servers.refused_dotnet, path=FIRST_VISIT, runs_dotnet=False),
        Case("Stopped files without isolation case", partial(check_stopped_files, "a page that cannot run .NET",
            FAILED_WORKER_TOAST), chromium, servers.without_worker, path=FIRST_VISIT, runs_dotnet=False),
        *(Case(f"Ended .NET case after {cause}", partial(check_ended_dotnet, cause, *end), failing_chromium,
            servers.app, RECORD_TOLD + HOLD_ICONS, path=FIRST_VISIT) for cause, end in DOTNET_ENDS.items()),
        Case("Ended start case", check_ended_start, failing_chromium, servers.app, END_START,
            path=FIRST_VISIT, runs_dotnet=False),
        Case("Long loading case", check_long_loading, chromium, servers.app, RECORD_TOLD + HOLD_ICONS + ASK_OFTEN,
            path=FIRST_VISIT),
        Case("Blocked database case", check_blocked_database, chromium, servers.app, BLOCK_DATABASE, path=FIRST_VISIT),
        # For about 30 seconds after a write, Chromium goes by the free space that it read for the site before. The page
        # that plants the files writes to the database, so after it the limit of this case would come too late.
        Case("Full database case", check_full_database, chromium, servers.app, path=FIRST_VISIT),
        Case("Calls of .NET case", check_game_files, chromium, servers.app, path=FIRST_VISIT),
        Case("Game lists case", check_game_lists, chromium, servers.app, RECORD_TOLD + RECORD_GAMES, path=FIRST_VISIT),
        Case("Game note case", check_game_note, chromium, servers.app, RECORD_TOLD + HOLD_ICONS, path=FIRST_VISIT),
        Case("Member lists case", check_member_lists, chromium, servers.app, RECORD_TOLD, path=FIRST_VISIT),
        Case("Member filters case", check_member_filters, chromium, servers.app, RECORD_TOLD, path=FIRST_VISIT),
        Case("Tile elements case", check_tile_elements, chromium, servers.app, RECORD_TOLD, path=FIRST_VISIT),
        Case("Member texts case", check_member_texts, chromium, servers.app, RECORD_TOLD, path=FIRST_VISIT),
        Case("Long lists case", check_long_lists, chromium, servers.app, RECORD_TOLD, path=FIRST_VISIT),
    ]


# Whether .NET runs on the page that ran RECORD_MAIN, and whether it failed to start there.
FAILED_START = f"{TOASTS}.some(([title]) => title === {json.dumps(MISSING_TITLE)})"
DOTNET_STATE = f"[{MAIN_ENDED}, {FAILED_START}]"

# The name of the visit whose page stays open during all cases.
LONG_VISIT = "Long visit"

# The seconds that a page stays open after its case and the start of its .NET, so that an error of its end still counts.
END_SECONDS = 0.5


# Prints the name of the case, runs it on a page of its own and saves a screenshot of the page when one of its checks
# failed. A Chromium that does not do what it is told fails the case. The page closes after the case, because the pages
# of all cases, each with .NET and the game data, need more memory than the hosted machine has.
def run_case(case, results):
    print(f"{case.name}:")
    failed_before = len(results.failed)

    try:
        with closing(Page(case.chromium, RECORD_MAIN + (case.script or ""))) as page:
            page.open(case.server.address, case.path)
            run_checks(case, page, results)
            wait_for_end(case, page, results)

            if len(results.failed) > failed_before:
                page.save_screenshot(case.name)
    except PAGE_ERRORS as error:
        results.check(case.name, False, f"the case could not run: {error!r}")


# Opens the page of the long visit, waits until its .NET runs, runs the cases meanwhile, and checks that .NET still runs
# there. A page that does not come so far fails the long visit by its name.
def run_cases(cases, chromium, server, results):
    visit = Case(LONG_VISIT, lambda page, results: None, chromium, server)

    try:
        with closing(Page(chromium, RECORD_MAIN)) as page:
            page.open(server.address, visit.path)
            page.wait_for(MAIN_ENDED, True, START_SECONDS + DOTNET_SECONDS)

            for case in cases:
                run_case(case, results)

            wait_for_end(visit, page, results)
    except PAGE_ERRORS as error:
        results.check(visit.name, False, f"the page did not stay open: {error!r}")


# Runs the checks of the case on its page. A step that does not come about and an expression that fails in the page end
# the case and fail it.
def run_checks(case, page, results):
    try:
        case.check(page, results)
    except (DevToolsError, StepFailure) as failure:
        results.check(case.name, False, f"the case ended at a step that failed: {failure}")


# Waits until .NET runs on the page of the case or failed to start, then END_SECONDS more, and checks that it runs.
# Waits for no .NET when the case keeps it from its start or has taken the page out of the app.
def wait_for_end(case, page, results):
    runs_dotnet = case.runs_dotnet and page.value("location.href").startswith(case.server.address)

    if runs_dotnet:
        page.waits_for(f"{DOTNET_STATE}.includes(true)", True, DOTNET_SECONDS)

    time.sleep(END_SECONDS)

    if runs_dotnet:
        state = page.value(DOTNET_STATE)
        results.check(f".NET at the end of the {case.name}", state == [True, False],
            f"whether .NET runs and whether it failed to start: {state}, expected {[True, False]}, the error log holds "
            f"{page.described(ERROR_LOG)}")


# Checks that every request that reached a server or left a page lies under the subpath of its server.
def check_requests(chromiums, servers, results):
    outside = [path for server in servers for path in server.paths if not path.startswith(SUBPATH)]
    addresses = tuple(server.address for server in servers)
    requested = [event["request"]["url"] for chromium in chromiums
        for event in chromium.events_of("Network.requestWillBeSent")]
    outside += [url for url in requested if not url.startswith(addresses + ("data:", "blob:"))]
    count = sum(len(server.paths) for server in servers)
    results.check("Every request under the subpath", not outside,
        f"{count} requests reached the servers, and these lie outside the subpath: {outside}")


# Checks that no page threw an uncaught error and that no log of Chromium reports one.
def check_uncaught(chromiums, results):
    thrown = [event["exceptionDetails"].get("exception", {}).get("description") or event["exceptionDetails"]["text"]
        for chromium in chromiums for event in chromium.events_of("Runtime.exceptionThrown")]

    for chromium in chromiums:
        with open(chromium.log_name, encoding=ENCODING, errors="replace") as log:
            thrown += [line.strip() for line in log if "Uncaught" in line]

    results.check("No uncaught error", not thrown, f"uncaught errors: {thrown}")


# Prints the log of the stopped Chromium.
def print_log(chromium):
    print(f"Chromium's log {chromium.log_name}:")

    with open(chromium.log_name, encoding=ENCODING, errors="replace") as log:
        print(log.read())


# Runs the cases and the checks of the whole run, and exits 1 when one failed.
def main():
    servers = Servers()
    chromium = Chromium(os.path.join(TEMP, "chromium-subpath.txt"))
    failing_chromium = Chromium(os.path.join(TEMP, "chromium-failing.txt"),
        f"--user-data-dir={user_data({})}")
    blocked_chromium = Chromium(os.path.join(TEMP, "chromium-blocked-storage.txt"),
        f"--user-data-dir={user_data(CHROME_BLOCKED_STORAGE)}")
    chromiums = [chromium, failing_chromium, blocked_chromium]
    results = Results()

    try:
        cases = cases_of(chromium, failing_chromium, blocked_chromium, servers)
        run_cases(cases, chromium, servers.app, results)
        check_requests(chromiums, servers.all, results)
    finally:
        servers.release_dotnet()

        for started_chromium in chromiums:
            started_chromium.stop()

        servers.stop()

    check_uncaught([chromium, blocked_chromium], results)

    if results.failed:
        print(f"::error::{len(results.failed)} failed checks of the browser app under a subpath: "
            f"{', '.join(results.failed)}")

        for ended_chromium in chromiums:
            print_log(ended_chromium)

        sys.exit(1)

    print("The browser app ran under a subpath and passed every check.")


main()
