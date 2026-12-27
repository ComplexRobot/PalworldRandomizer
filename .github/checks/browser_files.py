# The checks of the two game files in a real browser, for browser_subpath.py: the messages of a first visit cover no
# control that it needs on Setup, the keyboard goes through the controls in the order in which they show, the user
# chooses and drops files there, and the browser remembers them for the next visit where it can. Headless Chromium asks
# for no permission after a reload, as a browser that the user allowed to read the files on every visit. DevTools can
# choose no file in the dialog whose files the browser can remember, so that dialog ends here as after a cancel or in a
# folder that the browser refuses. browsers/file_checks.py uses the dialogs and the question of the installed browsers.
import contextlib
import json
import tempfile
from dataclasses import replace
from itertools import pairwise
from pathlib import Path

from browser_app import (ALL_TOASTS, LONG_ERROR, NEWEST_TOAST, SHOWN_PAGE, TOASTS, check_logged, meet_error,
    restarts, wait_for_start)
from browser_category_parts import DROPDOWN
from browser_chromium import TEMP
from browser_page import AREA
from browser_text_size import SHOWN_TOASTS, WINDOW
from browsers.planted_files import KEPT_NAMES, PLANTED_CONTENTS, PLANTED_FILES
from cases.geometry import bottom, overlaps, right
from driver.rectangle import Rectangle

ARCHIVE, MAPPINGS = PLANTED_FILES.values()

# The folder of the user that Chromium refuses, in which Steam puts the games on Linux.
REFUSED_FOLDER = Path.home() / ".local" / "share"

# Run before every document: takes what Firefox and Safari do not have from the page.
WITHOUT_HANDLES = "delete globalThis.showOpenFilePicker; delete DataTransferItem.prototype.getAsFileSystemHandle;"

# Run before every document: gives the page the name and the touch screen of the browser of an iPad.
NAME_IPAD = """Object.defineProperties(Navigator.prototype, {
    userAgent: { value: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/605.1.15' },
    maxTouchPoints: { value: 5 },
});"""

# The input of the ordinary dialog that is open, and the endings of the files that it shows.
OPEN_INPUT = "document.querySelector('input[type=\"file\"]')"
SHOWN_ENDINGS = f"{OPEN_INPUT}?.accept"

# The language dropdown and the controls in the boxes of the files, in the order of the keyboard and of a screen reader,
# each by its name with its area, and their number on a first visit: the dropdown, and in each box the first button, the
# text box, the warning and the second button.
CONTROLS = f"""[{DROPDOWN}, ...document.querySelectorAll('.file-box :is(textarea, button)')].map(control =>
    [control.ariaLabel ?? (control.labels[0] ?? control).textContent, {AREA}(control)])"""
FIRST_CONTROLS = 9

# The share of the width of a text box, from its left side, that three messages have to leave free.
FREE_SHARE = 1 / 4


# The box of the file with the name.
def box_of(name):
    key = next(key for key, file in PLANTED_FILES.items() if file == name)
    return f"document.querySelector('[data-game-file={json.dumps(key)}]')"


# The button at the place in the box of the file: the first opens the dialog whose files the browser can remember, and
# the second the ordinary one.
def button_of(name, place):
    return f"{box_of(name)}.querySelectorAll('.framed-button')[{place}]"


# The state of the box of the file: its text, whether it shows that the app cannot open the file, and whether Setup
# says below it that the browser does not remember the file.
def box_state(name):
    return f"""(box => {{
        const text = box?.querySelector('textarea');
        const note = box?.nextElementSibling.textContent;
        return [text?.value, text?.ariaInvalid === 'true', note?.includes('the next time you open')];
    }})({box_of(name)})"""


# What marks the box of the file with the name: whether its border and its shadow have the color of the accents, the
# style of its outline, and whether its background has the color of a marked surface.
def box_marks(name):
    return f"""(box => {{
        const colorOf = name => {{
            const probe = document.createElement('i');
            probe.style.color = `var(${{name}})`;
            document.body.append(probe);
            const {{ color }} = getComputedStyle(probe);
            probe.remove();
            return color;
        }};
        const style = getComputedStyle(box);
        const accent = colorOf('--color-accent');
        return [style.borderTopColor === accent, style.boxShadow.startsWith(accent), style.outlineStyle,
            style.backgroundColor === colorOf('--color-accent-surface')];
    }})({box_of(name)})"""


# The title and the text of the toast for the file with the name when no visit before chose it.
def missing_file_toast(name):
    return [f"{name} is missing", f"The app needs {name} to read the game data. Choose the file in its box on Setup."]


# The states of a box: without a file, with one that the browser remembers, and with one for this visit alone.
EMPTY = ["", True, False]

# The marks of a box: the glow while the app needs its file, that with files over it, and none.
GLOWING = [True, True, "none", False]
DRAGGED_OVER = [True, True, "dashed", True]
UNMARKED = [False, False, "none", False]


# The state of the box with the file that the browser remembers.
def kept(name):
    return [name, False, False]


# The state of the box with the file that the browser forgets at the end of the visit.
def unkept(name):
    return [name, False, True]


# A new folder in the folder that holds both game files, which pass the test of the app, until the block ends.
@contextlib.contextmanager
def game_folder(parent):
    parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(dir=parent) as folder:
        for key, name in PLANTED_FILES.items():
            Path(folder, name).write_bytes(PLANTED_CONTENTS[key])

        yield Path(folder)


# Drops the files on the box of the file with the name.
def drop_on(page, name, *files):
    page.drop_files(page.area_of(box_of(name)).center, *files)


# Checks the states of both boxes under the name.
def check_boxes(page, results, name, archive, mappings):
    results.check_value(page, name, f"[{box_state(ARCHIVE)}, {box_state(MAPPINGS)}]", [archive, mappings])


# Checks the marks of both boxes under the name.
def check_marks(page, results, name, archive, mappings):
    results.check_value(page, name, f"[{box_marks(ARCHIVE)}, {box_marks(MAPPINGS)}]", [archive, mappings])


# Checks that the app starts again after a reload with both files, without Setup and without a message. Setup shows a
# file as remembered before the browser has saved it, so this waits for the database first.
def check_next_visit(page, results):
    page.wait_for(KEPT_NAMES, list(PLANTED_FILES))
    restarted = restarts(page)
    results.check_value(page, "Next visit with both files remembered",
        f"[{TOASTS}, {SHOWN_PAGE}.querySelector('.search-box') !== null]", [[], True])
    return restarted


# Checks on a first visit, in a window as large as that of the desktop app at its start, that the messages about both
# files show, that none lies over the language dropdown or a control in the boxes, not even over an edge, and that a
# third message leaves the way to each file free.
def check_free_controls(page, results):
    page.set_size(*WINDOW)
    results.check_value(page, "Messages about both files on a first visit", f"[{TOASTS}, {SHOWN_TOASTS}]",
        [[missing_file_toast(ARCHIVE), missing_file_toast(MAPPINGS)], [True, True]])
    page.save_screenshot("Setup-on-a-first-visit")
    controls = [(name, Rectangle(*area)) for name, area in page.value(CONTROLS)]
    results.check("Number of controls on a first visit", len(controls) == FIRST_CONTROLS, f"the controls {controls}")
    check_uncovered(page, results, "Controls of Setup beside the messages", controls)
    check_order(results, controls)
    check_third_message(page, results)
    page.set_size()


# Checks under the name that no message lies over one of the areas, each of which comes with its name.
def check_uncovered(page, results, name, areas):
    toasts = [Rectangle(*area) for area in page.value(f"{ALL_TOASTS}.map({AREA})")]
    covered = [part for part, area in areas if any(overlaps(area, toast) for toast in toasts)]
    results.check(name, not covered, f"the messages {toasts} cover {covered} of {areas}")


# Checks that each control, in the order of the keyboard, lies at the right of the one before it or below it.
def check_order(results, controls):
    wrong = [f"{name} after {before}" for (before, first), (name, second) in pairwise(controls)
        if second.top < bottom(first) and (second.left < right(first) or bottom(second) <= first.top)]
    results.check("Controls of Setup in the order in which they show", not wrong, f"{wrong} among {controls}")


# Checks that a third message, which this closes again, leaves the first button of each box and the left part of each
# text box free.
def check_third_message(page, results):
    page.value(meet_error(LONG_ERROR))
    results.check_value(page, "Three messages on a first visit", SHOWN_TOASTS, [True] * 3)
    page.save_screenshot("Setup-with-three-messages")
    buttons = [(f"button of {name}", page.area_of(button_of(name, 0))) for name in (ARCHIVE, MAPPINGS)]
    boxes = [(name, page.area_of(f"{box_of(name)}.querySelector('textarea')")) for name in (ARCHIVE, MAPPINGS)]
    parts = [(f"left part of the text box of {name}", replace(area, width=area.width * FREE_SHARE))
        for name, area in boxes]
    check_uncovered(page, results, "Way to each file beside three messages", buttons + parts)
    page.click_element(f"{NEWEST_TOAST}.querySelector('.close-toast')")
    page.wait_for(f"{ALL_TOASTS}.length", 2)


# Checks on a first visit each way to choose a file and what the next visits remember of it.
def check_files(page, results):
    wait_for_start(page)
    page.catch_file_dialogs()
    check_boxes(page, results, "Setup on a first visit", EMPTY, EMPTY)
    check_free_controls(page, results)

    with game_folder(Path(TEMP)) as folder, game_folder(REFUSED_FOLDER) as refused:
        check_refused_folder(page, results, folder, refused)
        check_drops(page, results, folder)

        if check_next_visit(page, results):
            check_missing_file(page, results, folder)


# Checks that the dialog that gives no file changes nothing, that the ordinary one gives a file from a folder that
# Chromium refuses, that a dropped one from there works too, and that Setup says that the browser remembers neither.
def check_refused_folder(page, results, folder, refused):
    page.click_element(button_of(ARCHIVE, 0))
    page.click_element(button_of(ARCHIVE, 1))
    results.check_value(page, "Ordinary dialog for archives", SHOWN_ENDINGS, ".pak")
    check_boxes(page, results, "Boxes after a dialog without a file", EMPTY, EMPTY)
    results.check_value(page, "No error after a dialog without a file", f"{TOASTS}.length", 2)
    page.choose_file(refused / ARCHIVE)
    check_boxes(page, results, "File of a refused folder", unkept(ARCHIVE), EMPTY)
    drop_on(page, ARCHIVE, folder / ARCHIVE)
    check_boxes(page, results, "Dropped file", kept(ARCHIVE), EMPTY)
    drop_on(page, ARCHIVE, refused / ARCHIVE)
    check_boxes(page, results, "Dropped file of a refused folder", unkept(ARCHIVE), EMPTY)
    restarts(page)
    check_boxes(page, results, "Next visit after a file of a refused folder", EMPTY, EMPTY)


# Checks that the boxes of needed files glow, that a drag marks the box under it alone, a dropped folder, a drop beside
# the boxes and a drop of both files on one box.
def check_drops(page, results, folder):
    beside = page.area_of("document.querySelector('.tab-strip')").center
    page.drag_files(("dragEnter", "dragOver"), page.area_of(box_of(ARCHIVE)).center, folder / ARCHIVE)
    check_marks(page, results, "Marked box under a drag", DRAGGED_OVER, GLOWING)
    # The page gets no dragover from the first move onto another element.
    page.drag_files(("dragOver", "dragOver"), beside, folder / ARCHIVE)
    check_marks(page, results, "Glowing boxes beside a drag", GLOWING, GLOWING)
    drop_on(page, ARCHIVE, folder)
    check_boxes(page, results, "Dropped folder", [folder.name, True, True], EMPTY)
    page.drop_files(beside, folder / MAPPINGS)
    drop_on(page, MAPPINGS, folder / ARCHIVE, folder / MAPPINGS)
    check_boxes(page, results, "Both files dropped on one box", kept(ARCHIVE), kept(MAPPINGS))
    check_marks(page, results, "No mark on boxes with good files", UNMARKED, UNMARKED)


# Checks that Setup names a remembered file at the next visit that the system does not let the browser read, with the
# error of the browser in the error log, and one that is gone.
def check_missing_file(page, results, folder):
    (folder / ARCHIVE).chmod(0)
    restarts(page)
    check_boxes(page, results, "Remembered file that nobody may read", [ARCHIVE, True, False], kept(MAPPINGS))
    check_logged(page, results, "Error log entry of a file that nobody may read", f"The app cannot read {ARCHIVE}: ")
    (folder / ARCHIVE).unlink()
    restarts(page)
    check_boxes(page, results, "Remembered file that is gone", [ARCHIVE, True, False], kept(MAPPINGS))


# Checks in a browser without handles, as Firefox and Safari are, that the one button opens the ordinary dialog, that a
# chosen and a dropped file work and that Setup says that the browser remembers neither, which the next visit shows.
def check_unkept_files(page, results):
    wait_for_start(page)
    page.catch_file_dialogs()
    results.check_value(page, "One dialog in a browser without handles",
        f"{box_of(ARCHIVE)}.querySelectorAll('.framed-button').length", 1)

    with game_folder(Path(TEMP)) as folder:
        page.click_element(button_of(MAPPINGS, 0))
        results.check_value(page, "Ordinary dialog for mapping files", SHOWN_ENDINGS, ".usmap")
        page.choose_file(folder / MAPPINGS)
        check_boxes(page, results, "Chosen file without a handle", EMPTY, unkept(MAPPINGS))
        drop_on(page, ARCHIVE, folder / ARCHIVE)
        check_boxes(page, results, "Dropped file without a handle", unkept(ARCHIVE), unkept(MAPPINGS))
        restarts(page)
        check_boxes(page, results, "Next visit in a browser without handles", EMPTY, EMPTY)


# Checks in a browser that blocks the storage that the app takes a dropped file, and that Setup says that the browser
# does not remember it.
def check_unkept_drop(page, results):
    with game_folder(Path(TEMP)) as folder:
        drop_on(page, MAPPINGS, folder / MAPPINGS)
        check_boxes(page, results, "Dropped file with blocked storage", EMPTY, unkept(MAPPINGS))


# Checks that the dialog of an iPad shows every file.
def check_ipad_dialog(page, results):
    wait_for_start(page)
    page.catch_file_dialogs()
    page.click_element(button_of(ARCHIVE, 0))
    results.check_value(page, "Dialog without a filter on an iPad", SHOWN_ENDINGS, "")
