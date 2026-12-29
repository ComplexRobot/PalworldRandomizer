# The checks of the test and the loading of the two game files on Setup in a real browser, for browser_subpath.py: the
# user drops the made-up files of made_up_game_files.py on their boxes, and Setup and the toasts tell what came out.
# Each check runs on a page of its own that ran RECORD_TOLD, as on a first visit unless it says otherwise.
import json
import math
from contextlib import contextmanager
from pathlib import Path

from browser_app import (ALL_TOASTS, CLOSE_TOAST, ERROR_LOG, PLUS, SCROLL_ROOM_OF, SHOWN_PAGE, SHOWS_NEW_TAB_PAGE,
    TOAST_TEXTS, TOASTS, check_logged, restarts, wait_for_start)
from browser_chromium import TEMP
from browser_dates import MESSAGE_ON_SCREEN, press_in_view
from browser_files import ARCHIVE, MAPPINGS, box_of, check_boxes, drop_on, game_folder, kept, unopened
from browser_icons import check_damaged_icons, check_pictures
from browser_page import PAGE_HEIGHT, PAGE_WIDTH
from browser_pages import SCROLLER
from browser_phone import UPRIGHT_SIZE
from browser_starts import FULL_ERROR, NOT_STARTED_TOAST
from browser_strip_layout import SETTINGS_BUTTON
from browsers.database_requests import RESULT_OF
from browsers.faulty_dotnet_handler import DOTNET_SCRIPT
from browsers.loaded_game_data import ICON_DATABASE, ICON_NAMES, ICON_PART, ready
from browsers.planted_files import PLANTED_FILES
from browsers.script_constants import constant
from browsers.settings_key import SETTINGS_KEY
from browsers.start_limits import DOTNET_SECONDS, LOAD_SECONDS
from desktop.setup_texts import (ARCHIVE_DAMAGED, ENDED_TITLE, LOADING, LOADING_FAILED, LOADING_FAILED_TITLE,
    MAPPINGS_ADVICE, MAPPINGS_DAMAGED, OLD_MAPPINGS, OLD_MAPPINGS_TOAST, PASSED_TITLE, REFUSED_TITLE, STOPPED, UNOPENED,
    VERSION_TEXT, VERSION_TITLE, WAITING, WORKS)
from driver.refused_files import GameFileState, refusal_of
from made_up_game_files import (ARCHIVE_WITHOUT_CAGES_FILE, BROKEN_ICONS_ARCHIVE_FILE, BROKEN_LISTS_ARCHIVE_FILE,
    CUT_ARCHIVE_FILE, DAMAGED_MAPPINGS_FILE, GAME_VERSION, LATER_ARCHIVE_FILE, LATER_VERSION, OLD_MAPPINGS_FILE,
    UPDATED_ARCHIVE_FILE, write_files)

# The button that tests the files again.
TEST_AGAIN_BUTTON = f"{SHOWN_PAGE}.querySelector('.files-status button:last-of-type')"

# What Setup says about the files.
STATUS = f"{SHOWN_PAGE}?.querySelector('.files-status [role=\"status\"]')?.textContent"
TESTING = "Testing the files."
BROKEN_ARCHIVE = f"{ARCHIVE_DAMAGED.format(ARCHIVE)} Repair the game, or choose another file."
BROKEN_MAPPINGS = f"{MAPPINGS_DAMAGED.format(MAPPINGS)} Download it again, or choose another file."
UNTESTED = "{} could not be tested yet, because the test needs the other file."

# What the error log says of things for the lists of the page that .NET cannot read.
LISTS_UNREADABLE = "Words, symbols or columns for the lists are missing in the game files or cannot be read."

# What the error log says of tables and pictures for the icons that .NET cannot read.
ICONS_UNREADABLE = "Characters concerned: "

# The title and the text of each toast about the files.
PASSED_TOAST = [PASSED_TITLE, "Both files passed the test. Open a new tab to go on."]
FAILED_TOAST = [LOADING_FAILED_TITLE, LOADING_FAILED]
VERSION_TOAST = [VERSION_TITLE, VERSION_TEXT.format(LATER_VERSION)]
ENDED_TOAST = [ENDED_TITLE, "The part of the app for this work has stopped. Reload the page to start it again."]

# Run before every document: keeps each text of the status of the files and each toast that showed, in their order,
# also those that are gone again.
TOLD = "globalThis.browserCheckTold"
RECORD_TOLD = f"""{TOLD} = {{ statuses: [], toasts: [], seen: new WeakSet() }};
new MutationObserver(() => {{
    const status = {STATUS};

    if (status !== undefined && status !== {TOLD}.statuses.at(-1)) {{
        {TOLD}.statuses.push(status);
    }}

    {ALL_TOASTS}.filter(toast => !{TOLD}.seen.has(toast)).forEach(toast => {{
        {TOLD}.seen.add(toast);
        {TOLD}.toasts.push({TOAST_TEXTS}(toast));
    }});
}}).observe(document, {{ subtree: true, childList: true, characterData: true }});
"""

# The toasts since the last look.
TOLD_TOASTS = f"{TOLD}.toasts"

# The same toasts without the advice in the one about a new version, which does not matter once both files passed, and
# the toasts about the test alone.
TOASTS_WITHOUT_ADVICE = (f"{TOLD_TOASTS}.map(([title, text]) => [title, "
    f"title === '{VERSION_TITLE}' ? text.replace('{MAPPINGS_ADVICE}', '') : text])")
TOASTS_ON_TEST = f"{TOLD_TOASTS}.filter(([title]) => title !== '{VERSION_TITLE}')"

# The texts of the status since the last look, and what forgets them and the toasts.
TOLD_STATUSES = f"{TOLD}.statuses"
FORGET_TOLD = f"({TOLD}.toasts = [], {TOLD}.statuses = [], null)"

# Run before every document: holds back the database of the icons from .NET, which waits for it during the loading,
# from hold until release.
GATE = "globalThis.browserCheckGate"
HOLD_ICONS = f"""{{
    const open = IDBFactory.prototype.open;
    const listen = EventTarget.prototype.addEventListener;
    const gate = {{ opened: Promise.withResolvers(), isHeld: false }};
    {GATE} = gate;
    IDBFactory.prototype.open = function (name, ...options) {{
        const request = open.call(this, name, ...options);

        if (name === '{ICON_DATABASE}') {{
            request.addEventListener = (type, act) => listen.call(request, type, event => {{
                if (type !== 'success') {{
                    act(event);
                    return;
                }}

                gate.isHeld = true;
                gate.opened.promise.then(() => {{ act(event); }});
            }});
        }}

        return request;
    }};
}}
"""
IS_HELD = f"{GATE}.isHeld"
RELEASE = f"{GATE}.opened.resolve()"

# Run before every document: a browser that blocks every database, and how often the page asked for one.
REFUSED_DATABASES = "globalThis.browserCheckRefusedDatabases"
BLOCKED_ERROR = "The browser check blocks the database."
BLOCK_DATABASE = f"""{REFUSED_DATABASES} = 0;
IDBFactory.prototype.open = () => {{
    {REFUSED_DATABASES}++;
    throw new DOMException('{BLOCKED_ERROR}', 'SecurityError');
}};
"""

# Takes all memory of .NET in blocks from large to small, down to 16 bytes. While more is left, chance decides which
# request of .NET fails first, and a failed one of zlib for an icon ends only the loading.
TAKE_MEMORY = """(() => {
    const { Module: runtime } = getDotnetRuntime(0);

    for (let size = 2 ** 28; size >= 16; size /= 2) {
        while (runtime._malloc(size) !== 0) {
        }
    }
})()"""

# What makes .NET end, by the cause that a check names, each with the texts of which the error log then holds one. The
# exit and the fault throw an error too. .NET without memory can also fall silent.
ENDED = ".NET ended"
DOTNET_ENDS = {
    "a loading without memory": (TAKE_MEMORY, (ENDED, ".NET does not answer any more.")),
    "an exit of .NET": ("getDotnetRuntime(0).exit(1, 'planted')", (ENDED,)),
    "a fault of .NET": ("getDotnetRuntime(0).Module.abort('planted')", (ENDED,)),
}

# Run before every document: ends .NET while the page creates it, at the message of a thread that comes after the
# runtime is ready and before the page has it. Notes whether the page had the runtime at the end.
HAD_RUNTIME = "globalThis.browserCheckHadRuntime"
END_START = f"""{{
    let framework = null;
    globalThis.Worker = class extends Worker {{
        constructor(...options) {{
            super(...options);
            framework ??= import(new URL('_framework/{DOTNET_SCRIPT}', document.baseURI));
            this.addEventListener('message', async event => {{
                if (Object.values(event.data ?? {{}}).some(part => part?.monoCmd === 'ioStarted')) {{
                    const {{ exit }} = await framework;
                    {HAD_RUNTIME} = globalThis.getDotnetRuntime?.(0) !== undefined;

                    try {{
                        exit(1, new Error('planted'));
                    }} catch (error) {{
                        console.debug(`The exit of .NET threw: ${{error}}`);
                    }}
                }}
            }});
        }}
    }};
}}
"""

# The milliseconds between two questions of the page to .NET during a loading, and how many in a row may stay without an
# answer.
QUESTIONS_SCRIPT = Path("PalworldRandomizer.DomRenderer/Browser/WatchAnswers.ts").read_text(encoding="utf-8")
QUESTION_MILLISECONDS = int(constant("QuestionMilliseconds", QUESTIONS_SCRIPT))
MOST_UNANSWERED = int(constant("MostUnanswered", QUESTIONS_SCRIPT))

# The milliseconds between two questions in a check of a long loading.
SHORT_QUESTION_MILLISECONDS = 500

# Run before every document: lets the page ask that often, and counts the questions.
QUESTIONS = "globalThis.browserCheckQuestions"
ASK_OFTEN = f"""{{
    const start = globalThis.setInterval;
    {QUESTIONS} = 0;
    globalThis.setInterval = (act, milliseconds, ...values) => milliseconds !== {QUESTION_MILLISECONDS}
        ? start(act, milliseconds, ...values)
        : start(() => {{
            {QUESTIONS}++;
            act();
        }}, {SHORT_QUESTION_MILLISECONDS});
}}
"""

# The icons in the database: the name, the type and the second to the fourth character of each. Puts OLD_ICON in the
# place of each when told so.
OLD_ICON = "(OLD)"
ICONS = f"""(async replaces => {{
    const resultOf = {RESULT_OF};
    const database = await resultOf(indexedDB.open('{ICON_DATABASE}'));

    try {{
        const icons = database.transaction('{ICON_PART}', 'readwrite').objectStore('{ICON_PART}');
        const names = await resultOf(icons.getAllKeys());
        const files = await resultOf(icons.getAll());

        if (replaces) {{
            const old = new Blob(['{OLD_ICON}'], {{ type: 'image/png' }});
            await Promise.all(names.map(name => resultOf(icons.put(old, name))));
        }}

        return await Promise.all(files.map(async (file, place) =>
            [names[place], file.type, await file.slice(1, 4).text()]));
    }} finally {{
        database.close();
    }}
}})"""

# Whether the plus is highlighted, and the version of the game in the saved settings.
IS_PLUS_NEXT = f"{PLUS}.dataset.next === 'true'"
SAVED_VERSION = f"JSON.parse(localStorage.getItem({json.dumps(SETTINGS_KEY)}) ?? '{{}}').GameVersion ?? null"

# How far the main part of the page can scroll.
PAGE_SCROLL_ROOM = f"{SCROLL_ROOM_OF}({SCROLLER})"

# The size of the page on a phone that stands upright and in a wide window.
PHONE = "phone"
WINDOW_SIZES = {PHONE: UPRIGHT_SIZE, "wide": (PAGE_WIDTH, PAGE_HEIGHT)}

# The button of the warning beside the box of the archive.
WARNING_BUTTON = f"{box_of(ARCHIVE)}.querySelector('.warning-button')"


# A new folder with the pair that passes under the names of the game files, and with every made-up file.
@contextmanager
def made_up_folder():
    with game_folder(Path(TEMP)) as folder:
        write_files(folder)
        yield folder


# Waits until the app of a first visit told that it needs both files, and forgets that.
def start_without_files(page):
    wait_for_start(page)
    page.wait_for(f"{TOLD_TOASTS}.length", 2)
    page.value(FORGET_TOLD)


# Drops both files of the folder that pass on the box of the archive.
def drop_pair(page, folder):
    drop_on(page, ARCHIVE, folder / ARCHIVE, folder / MAPPINGS)


# Checks under the name what Setup says about the files.
def check_status(page, results, name, expected):
    results.check_value(page, name, STATUS, expected, LOAD_SECONDS)


# Drops the pair of the folder, checks under the name that its game data loads, and waits for the saved version of the
# game.
def check_loaded_pair(page, results, name, folder):
    drop_pair(page, folder)
    check_status(page, results, name, ready())
    page.wait_for(SAVED_VERSION, GAME_VERSION)


# Checks under the name that exactly these toasts showed since the last look, in this order, and forgets them. The
# expression reads what the check compares of the toasts.
def check_told(page, results, name, expected, shown=TOLD_TOASTS):
    results.check_value(page, name, shown, expected)
    page.value(FORGET_TOLD)


# Checks that a first choice of both files loads the game data, that one toast says so, that the plus points to a new
# tab until a click, and that the browser keeps the icons and the version. Checks the pictures of the icons before and
# after damage to them. Then checks the next visit.
def check_first_loading(page, results):
    start_without_files(page)

    with made_up_folder() as folder:
        drop_pair(page, folder)
        check_status(page, results, "Setup after the first choice of both files", ready())
        check_told(page, results, "One toast for files that work", [PASSED_TOAST])
        results.check_value(page, "Saved version of the game", SAVED_VERSION, GAME_VERSION)
        results.check_value(page, "Highlighted plus after the first loading", IS_PLUS_NEXT, True)
        page.click_element(PLUS)
        results.check_value(page, "Plus after a click", IS_PLUS_NEXT, False)
        check_pictures(page, results)
        icons = page.value(f"{ICONS}(true)")
        results.check("Icons in the database", icons == [[name, "image/png", "PNG"] for name in ICON_NAMES],
            f"the database holds {icons}, expected {ICON_NAMES}")
        check_damaged_icons(page, results)
        check_next_loading(page, results, icons)


# Checks that the next visit opens the New Tab page and loads the remembered files without a toast, that Setup then says
# so, and that the icons are still there, which the visit does not write again.
def check_next_loading(page, results, icons):
    results.check("App after a reload", restarts(page), "the app started again")
    results.check_value(page, "New Tab page on the next visit", SHOWS_NEW_TAB_PAGE, True)
    page.click_element(SETTINGS_BUTTON)
    check_status(page, results, "Setup on the next visit", ready())
    results.check_value(page, "No highlighted plus on the next visit", IS_PLUS_NEXT, False)
    check_told(page, results, "No toast for remembered files", [])
    kept_icons = page.value(f"{ICONS}(false)")
    results.check("Icons kept after a reload", kept_icons == [[name, kind, OLD_ICON[1:4]] for name, kind, _ in icons],
        f"the database holds {kept_icons}, expected each icon as the check left it")


# Checks that the choice of another file during a loading leaves only the result for the newest files, in the window
# that WINDOW_SIZES names. The page ran HOLD_ICONS, so that the first loading waits until the check chose the other
# file. Saves pictures of the whole page on the way.
def check_newest_files(name, page, results):
    start_without_files(page)
    window = (page.become_phone if name == PHONE else page.set_size, *WINDOW_SIZES[name])

    with made_up_folder() as folder:
        later = folder / "later" / ARCHIVE
        later.parent.mkdir()
        later.write_bytes((folder / LATER_ARCHIVE_FILE).read_bytes())
        drop_pair(page, folder)
        check_status(page, results, f"Setup during the loading, {name}", LOADING)
        page.wait_for(IS_HELD, True)
        results.check_value(page, f"Highlighted plus during the loading, {name}", IS_PLUS_NEXT, True)
        save_whole_page(page, f"Setup-loading-{name}", *window)
        page.value(FORGET_TOLD)
        drop_on(page, ARCHIVE, later)
        check_status(page, results, f"Setup while the newest files wait, {name}", TESTING)
        page.value(RELEASE)
        check_status(page, results, f"Setup after the choice during a loading, {name}", ready(LATER_VERSION))
        statuses = page.value(TOLD_STATUSES)
        results.check(f"No result for the files before, {name}", ready() not in statuses, f"Setup said {statuses}")
        check_told(page, results, f"One toast for the newest files, {name}", [PASSED_TOAST])
        results.check_value(page, f"Saved version of the newest files, {name}", SAVED_VERSION, LATER_VERSION)
        save_whole_page(page, f"Setup-ready-{name}", *window)


# Checks what Setup and the toasts say about files with a fault and about an archive of a later version, and that the
# plus points to a new tab only after files that passed.
def check_other_files(page, results):
    wait_for_start(page)

    with made_up_folder() as folder:
        check_loaded_pair(page, results, "Setup before the files with a fault", folder)
        page.value(FORGET_TOLD)
        broken = f"{BROKEN_ARCHIVE}\n{UNTESTED.format(MAPPINGS)}"
        check_drop(page, results, "a damaged archive", (ARCHIVE, folder / CUT_ARCHIVE_FILE), broken,
            [[REFUSED_TITLE, broken]], False)
        check_refusal_logged(page, results, "a damaged archive", GameFileState.UNREADABLE,
            GameFileState.NOT_TESTED)
        check_failed_loading(page, results, folder)
        check_drop(page, results, "an archive of a later version", (ARCHIVE, folder / LATER_ARCHIVE_FILE),
            ready(LATER_VERSION), [PASSED_TOAST, VERSION_TOAST], True, TOASTS_WITHOUT_ADVICE)
        check_drop(page, results, "the first archive again", (ARCHIVE, folder / ARCHIVE), ready(), [PASSED_TOAST],
            True, TOASTS_ON_TEST)
        check_drop(page, results, "an archive with broken pictures", (ARCHIVE, folder / BROKEN_ICONS_ARCHIVE_FILE),
            ready(), [PASSED_TOAST], True)
        # Setup and the toast can say the same before the loading ends, and the text comes at its end.
        check_logged(page, results, "Error log entry of broken pictures", ICONS_UNREADABLE)
        check_log_entries(page, results, "One log entry of broken pictures", ICONS_UNREADABLE, 1)
        check_drop(page, results, "an archive with broken lists", (ARCHIVE, folder / BROKEN_LISTS_ARCHIVE_FILE),
            ready(), [PASSED_TOAST], True)
        check_logged(page, results, "Error log entry of broken lists", LISTS_UNREADABLE)
        check_log_entries(page, results, "One log entry of broken lists", LISTS_UNREADABLE, 1)
        broken = f"{WORKS.format(ARCHIVE)}\n{BROKEN_MAPPINGS}"
        check_drop(page, results, "a damaged mapping file", (MAPPINGS, folder / DAMAGED_MAPPINGS_FILE), broken,
            [[REFUSED_TITLE, broken]], False)
        check_refusal_logged(page, results, "a damaged mapping file", GameFileState.PASSED,
            GameFileState.UNREADABLE)
        check_drop(page, results, "an old mapping file", (MAPPINGS, folder / OLD_MAPPINGS_FILE), OLD_MAPPINGS,
            [OLD_MAPPINGS_TOAST], False)
        check_refusal_logged(page, results, "an old mapping file", GameFileState.PASSED,
            GameFileState.OUT_OF_DATE)


# Checks that one entry of the error log holds the exception with which .NET refused the files, by their states.
def check_refusal_logged(page, results, name, archive, mappings):
    check_log_entries(page, results, f"Log entry of {name}", refusal_of(archive, mappings), 1)


# Checks that the toast about a later version of the game advises a new mapping file when the present one does not fit.
def check_updated_game(page, results):
    start_without_files(page)

    with made_up_folder() as folder:
        check_loaded_pair(page, results, "Setup before the update of the game", folder)
        drop_on(page, MAPPINGS, folder / OLD_MAPPINGS_FILE)
        page.wait_for(STATUS, OLD_MAPPINGS)
        page.wait_for(f"{TOLD_TOASTS}.length", 2)
        page.value(FORGET_TOLD)
        title, text = VERSION_TOAST
        check_drop(page, results, "an update of the game", (ARCHIVE, folder / UPDATED_ARCHIVE_FILE), OLD_MAPPINGS,
            [OLD_MAPPINGS_TOAST, [title, text + MAPPINGS_ADVICE]], False)


# Checks what the app tells of an archive that passes the test and fails only at the loading. The toast about the test
# goes at once, so that a slow page may never show it.
def check_failed_loading(page, results, folder):
    drop_on(page, ARCHIVE, folder / ARCHIVE_WITHOUT_CAGES_FILE)
    check_status(page, results, "Setup after a loading that fails", LOADING_FAILED)
    results.check_value(page, "Toast after a loading that fails", TOASTS, [FAILED_TOAST])
    results.check_value(page, "Plus after a loading that fails", IS_PLUS_NEXT, False)
    check_logged(page, results, "Error log entry from a loading that fails", "CapturedCage")
    page.value(FORGET_TOLD)


# Drops the file on the box, which the pair names, and checks what Setup says then, which toasts the expression shown
# reads and whether the plus is highlighted.
def check_drop(page, results, name, drop, status, toasts, is_plus_next, shown=TOLD_TOASTS):
    box, file = drop
    drop_on(page, box, file)
    check_status(page, results, f"Setup after {name}", status)
    check_told(page, results, f"Toasts after {name}", toasts, shown)
    results.check_value(page, f"Plus after {name}", IS_PLUS_NEXT, is_plus_next)


# Checks that the files wait while the server holds back .NET, and that they go to .NET by themselves once it runs. The
# archive goes away in between, after the app looked at it, so Setup names it as a file that the app cannot open. It
# loads the files after a press of Test again once the archive is back.
def check_waiting_files(server, page, results):
    start_without_files(page)

    with made_up_folder() as folder:
        archive = folder / ARCHIVE
        content = archive.read_bytes()
        drop_pair(page, folder)
        check_status(page, results, "Setup while the server holds back .NET", WAITING)
        held = server.holds_dotnet(DOTNET_SECONDS)
        results.check(".NET held back by the server", held, f"the page asked for .NET: {held}")
        check_told(page, results, "No toast while the files wait", [])
        archive.unlink()
        server.release_dotnet()
        gone = f"{UNOPENED.format(ARCHIVE)}\n{UNTESTED.format(MAPPINGS)}"
        check_status(page, results, "Setup after the archive went away", gone)
        check_told(page, results, "Toast after the archive went away", [[REFUSED_TITLE, gone]])
        check_boxes(page, results, "Boxes after the archive went away", unopened(ARCHIVE), kept(MAPPINGS))
        check_warning(page, results)
        archive.write_bytes(content)
        press_in_view(page, TEST_AGAIN_BUTTON, page.tap_element)
        check_status(page, results, "Setup after another test", ready())


# Checks that Setup says that .NET has stopped on a page whose .NET does not start, for the cause that the name tells,
# and that the toast is the only one.
def check_stopped_files(name, toast, page, results):
    wait_for_start(page)

    with made_up_folder() as folder:
        drop_pair(page, folder)
        check_status(page, results, f"Setup with {name}", STOPPED)
        results.check_value(page, f"Toasts on Setup with {name}", TOASTS, [toast])


# Checks that Setup says that .NET has stopped when it breaks down during a loading, that one toast tells the user, that
# the error log holds one of the texts and that a further choice of a file changes nothing about it. The page ran
# HOLD_ICONS.
def check_ended_dotnet(cause, end, texts, page, results):
    wait_for_start(page)

    with made_up_folder() as folder:
        drop_pair(page, folder)
        page.wait_for(IS_HELD, True, LOAD_SECONDS)
        page.wait_for(STATUS, LOADING)
        page.value(FORGET_TOLD)
        print(f"The page gives this for {cause}: {page.described(end)}")
        page.value(RELEASE)
        check_status(page, results, f"Setup after {cause}", STOPPED)
        drop_on(page, ARCHIVE, folder / LATER_ARCHIVE_FILE)
        check_status(page, results, f"Setup with other files after {cause}", STOPPED)
        check_told(page, results, f"One toast after {cause}", [ENDED_TOAST])
        logged = page.described(ERROR_LOG)
        results.check(f"Error log entry after {cause}", any(text in logged for text in texts),
            f"the error log holds {logged}, expected one of {texts}")


# Checks that the toast about a failed start shows long before the one about a late start, that Setup says that .NET has
# stopped and that the error log holds the end. The page ran END_START.
def check_ended_start(page, results):
    wait_for_start(page)

    with made_up_folder() as folder:
        drop_pair(page, folder)
        results.check_value(page, ".NET ended before the page had it", HAD_RUNTIME, False)
        results.check_value(page, "One toast after an end of .NET at its start", TOASTS, [NOT_STARTED_TOAST])
        check_status(page, results, "Setup after an end of .NET at its start", STOPPED)
        check_logged(page, results, "Error log entry after an end of .NET at its start", ENDED)


# Checks that Setup goes on saying that it loads while a healthy .NET takes longer than the page waits for one that is
# silent, and that the loading then ends well. The page ran HOLD_ICONS and ASK_OFTEN.
def check_long_loading(page, results):
    start_without_files(page)

    with made_up_folder() as folder:
        drop_pair(page, folder)
        page.wait_for(IS_HELD, True, LOAD_SECONDS)
        questions = page.value(QUESTIONS) + MOST_UNANSWERED + 2
        asked = page.waits_for(f"{QUESTIONS} >= {questions}", True)
        results.check("Questions during a long loading", asked,
            f"the page asked {page.value(QUESTIONS)} times, expected at least {questions}")
        status = page.value(STATUS)
        results.check("Setup during a long loading", status == LOADING, f"Setup says {status!r}, expected {LOADING!r}")
        page.value(RELEASE)
        check_status(page, results, "Setup after a long loading", ready())
        check_told(page, results, "Toasts after a long loading", [PASSED_TOAST])


# Checks under the name that as many entries of the error log hold the text as the count says.
def check_log_entries(page, results, name, text, count):
    entries = page.value(f"({ERROR_LOG} ?? '').split('\\n\\n\\n')"
        f".filter(entry => entry.includes({json.dumps(text)})).length")
    results.check(name, entries == count,
        f"{entries} entries of the error log hold {text!r}, expected {count}: {page.described(ERROR_LOG)}")


# Checks that the game data loads in a browser that blocks the databases, and that the error log tells so for each game
# file at the start, when the app looks for a remembered one, and at its choice, and once for all icons. The page ran
# BLOCK_DATABASE.
def check_blocked_database(page, results):
    wait_for_start(page)

    with made_up_folder() as folder:
        drop_pair(page, folder)
        check_status(page, results, "Setup without a database", ready())
        refusals = page.value(REFUSED_DATABASES)
        results.check("Database blocked by the browser", refusals > 0,
            f"the browser refused the database {refusals} times")
        check_log_entries(page, results, "Log entries of a blocked database", BLOCKED_ERROR,
            2 * len(PLANTED_FILES) + 1)


# Checks that the game data loads in a browser that has no space left, and that the error log tells so for each game
# file, which the browser cannot remember, and once for all icons.
def check_full_database(page, results):
    wait_for_start(page)
    page.send("Storage.overrideQuotaForOrigin", {"origin": page.value("location.origin"), "quotaSize": 1})

    with made_up_folder() as folder:
        drop_pair(page, folder)
        check_status(page, results, "Setup without space for the icons", ready())
        icons = page.value(f"{ICONS}(false)")
        results.check("Icons refused by the browser", icons == [], f"the database holds {icons}")
        check_log_entries(page, results, "Log entries of a full database", FULL_ERROR, len(PLANTED_FILES) + 1)


# Gives the window the size, and saves a picture of the whole page once no toast covers it, for which the window is as
# high as the page needs.
def save_whole_page(page, name, set_size, width, height):
    set_size(width, height)
    page.wait_for(TOASTS, [])
    set_size(width, height + math.ceil(page.value(PAGE_SCROLL_ROOM)))
    page.save_screenshot(name)
    set_size(width, height)


# Checks that a tap opens the message of the warning beside the box of the archive on the screen of a phone, and saves a
# picture of it. The page is a phone from then on.
def check_warning(page, results):
    page.become_phone(*WINDOW_SIZES[PHONE])
    page.tap_element(CLOSE_TOAST)
    press_in_view(page, WARNING_BUTTON, page.tap_element)
    results.check_value(page, "Message of the warning beside a box on a phone", MESSAGE_ON_SCREEN, True)
    page.save_screenshot("Setup-warning-phone")
