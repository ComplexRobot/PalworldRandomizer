# The check that nothing on Setup moves when the warning of a game file comes or goes, in a real browser, for
# browser_subpath.py. It reads the layout at many widths of the page, first while the browser remembers both files and
# then once the archive is gone, which gives its box a warning and leaves its text as it is.
import json

from browser_app import TOLERANCE, restarts, wait_for_start
from browser_files import ARCHIVE, MAPPINGS, box_of, box_state, button_of, kept
from browser_page import NEXT_DRAWN
from browser_strip_layout import SETTINGS_BUTTON

# The widths of the page in CSS pixels. A warning that wraps can have a row of its own in a range of only 35 pixels.
WIDTHS = range(320, 1001, 10)

# Takes the archive from the folder of the site, in which the browser remembers it.
REMOVE_ARCHIVE = f"navigator.storage.getDirectory().then(folder => folder.removeEntry({json.dumps(ARCHIVE)}))"

# The state of the box of the archive once the file is gone.
GONE = [ARCHIVE, True, False]

# The layout once it stands still: the width and the height of the text box of the archive, the left and the top of the
# button in the box below it, both from the corner of Setup, and whether the warning stands beside the text box and in
# the box of the file.
SIZE = "size"
PLACE = "place"
IS_BESIDE = "isBeside"
LAYOUT = f"""(async () => {{
    const read = () => {{
        const box = {box_of(ARCHIVE)};
        const [setup, whole, text, warning, button] = [box.closest('.setup'), box, box.querySelector('textarea'),
            box.querySelector('.warning-button'), {button_of(MAPPINGS, 0)}].map(part => part?.getBoundingClientRect());
        return {{
            {SIZE}: [text.width, text.height],
            {PLACE}: [button.left - setup.left, button.top - setup.top],
            {IS_BESIDE}: warning !== undefined && warning.left >= text.right && warning.right <= whole.right
                && warning.top >= text.top && warning.bottom <= text.bottom,
        }};
    }};
    let last = null;
    let now = read();

    while (JSON.stringify(now) !== JSON.stringify(last)) {{
        await {NEXT_DRAWN};
        last = now;
        now = read();
    }}

    return now;
}})()"""


# The layout at each of WIDTHS. Fails the step when the page does not get a width. The page has its usual size in the
# end.
def layouts_of(page):
    layouts = {}

    for width in WIDTHS:
        page.set_size(width)
        layouts[width] = page.value(LAYOUT)

    page.set_size()
    return layouts


# Checks under the name that the part of the layout is the same at each width with the warning and without it.
def check_same(results, name, part, without, warned):
    changed = {width: (without[width][part], warned[width][part]) for width in WIDTHS
        if any(abs(now - before) > TOLERANCE
            for before, now in zip(without[width][part], warned[width][part], strict=True))}
    results.check(name, not changed, f"at {len(changed)} of {len(WIDTHS)} widths the warning changes it: {changed}")


# Runs every check of this file on the page, which has the buttons in each box that the name tells of.
def check_steady_boxes(buttons, page, results):
    wait_for_start(page)
    page.click_element(SETTINGS_BUTTON)
    page.wait_for(box_state(ARCHIVE), kept(ARCHIVE))
    without = layouts_of(page)
    page.value(REMOVE_ARCHIVE)
    restarts(page)
    page.wait_for(box_state(ARCHIVE), GONE)
    warned = layouts_of(page)
    check_same(results, f"Size of the text box beside a warning, {buttons}", SIZE, without, warned)
    check_same(results, f"Place of the button below a warning, {buttons}", PLACE, without, warned)
    apart = [width for width in WIDTHS if not warned[width][IS_BESIDE]]
    results.check(f"Warning beside the text box, {buttons}", not apart,
        f"at {len(apart)} of {len(WIDTHS)} widths the warning stands elsewhere: {apart}")
