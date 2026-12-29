# The checks of long texts at the lists of areas and characters in a real browser, for browser_subpath.py. On the tiles,
# the browser may break the word for a kind at a syllable of its language, a word as long as some languages need stays
# whole, and no letter of a name stands alone on its last line. On a phone with a touch screen, the control for the
# order has text as large as that of the search box and shows its longest choice whole. The search box shows its hint
# whole in small windows, also with large text.
from browser_app import TOLERANCE
from browser_category_parts import CUT_DROPDOWNS
from browser_game_data import made_up_folder, start_without_files
from browser_language_list import LANGUAGE_LIST
from browser_member_filters import ORDER
from browser_member_parts import LAY_OUT_ALL, LAY_OUT_NEAR, MEMBER_SEARCH, TILES, load_game, open_group
from browser_page import PAGE_HEIGHT, PAGE_WIDTH
from browser_pages import check_text_size
from browser_randomizer_parts import AREAS, SPAWNS, open_category
from browser_randomizer_sizes import WIDE_PARTS
from browser_text_size import CUT_TEXTS, LARGE, LARGER_PHONE, PHONE, STANDARD
from made_up_game_files import PAL, TEXT_ROW, WORDS, areas_archive, localized_path, structs, table_at

# The group with the predator of the archive.
PREDATORS = "Predators"

# A made-up word for a predator by the code of its language, which is also the name of its folder in the archive. The
# first one needs two lines. The other one has to fit in one, because Chromium knows no syllables of Polish.
KIND_WORDS = {"de": "Musterwortgefüge", "pl": "Wyobrażonej"}
WHOLE_LANGUAGE = "pl"

# The language of the name of the predator, the name, of which all but the last letter fits in a line, and the line that
# has to be its last one.
NAME_LANGUAGE = "en"
NAME = "Pal of the kind B"
LAST_LINE = "kind B"

# The language with a made-up heading of the number in the Palpedia, which is as long as the longest one of the game.
LONG_ORDER_LANGUAGE = "de"
LONG_ORDER = "Erfundene Registernummern"

# The word for the kind on the first tile, its language, and whether the browser breaks it at the syllables that it
# knows. The Chromium of the hosted machine knows none, so no check can see such a break there.
KIND_WORD = f"""(word => [word.textContent, word.lang, getComputedStyle(word).hyphens])(
    {TILES}[0].querySelector('.kind-word'))"""

# The windows of phones in CSS pixels, one of them turned sideways, and the text sizes in which the checks look at the
# hint of the search box.
PHONES = (PHONE, LARGER_PHONE, (412, 915), (480, 360))
TEXT_SIZES = (STANDARD, 24, LARGE)

# The text size of the hint of the search box.
HINT_SIZE = f"getComputedStyle({MEMBER_SEARCH}, '::placeholder').fontSize"

# Whether the search box shows its hint whole. A copy of the box holds the hint as its text in the size of the hint,
# and can scroll once the text is too long.
IS_HINT_WHOLE = f"""(box => {{
    const copy = box.cloneNode();
    box.after(copy);
    copy.value = box.placeholder;
    copy.style.fontSize = {HINT_SIZE};
    const isWhole = copy.value !== '' && copy.scrollWidth <= copy.clientWidth;
    copy.remove();
    return isWhole;
}})({MEMBER_SEARCH})"""


# The lines of the text in the part with the selector on the first tile. A letter begins a line when it stands lower
# than the one before.
def lines_of(selector):
    return f"""(text => {{
        const letter = document.createRange();
        const tops = [...text.data].map((_, place) => {{
            letter.setStart(text, place);
            letter.setEnd(text, place + 1);
            return letter.getBoundingClientRect().top;
        }});
        const starts = tops.flatMap((top, place) =>
            place === 0 || top > tops[place - 1] + {TOLERANCE} ? [place] : []);
        return starts.map((start, line) => text.data.slice(start, starts[line + 1]));
    }})({TILES}[0].querySelector('{selector}').firstChild)"""


# The archive with a predator, its name, the words for its kind and the heading of the number in the Palpedia.
def long_texts_archive():
    predator = f"PREDATOR_{PAL}"
    texts = [
        *(("NamePrefixTextTable", code, WORDS["Predator"], kind) for code, kind in KIND_WORDS.items()),
        ("WordTable", LONG_ORDER_LANGUAGE, WORDS["PalpediaNumber"], LONG_ORDER),
    ]
    tables = dict(table_at(structs({}), localized_path(table, folder), TEXT_ROW, {row: {"TextData": text}})
        for table, folder, row, text in texts)
    return areas_archive({predator: {"IsPal": 1, "IsBoss": 1, "Rarity": 1}}, more_files=tables,
        more_names={f"PAL_NAME_{predator}": NAME})


# Chooses the language with the code in the list of the languages.
def choose_language(page, code):
    row = f"rows.find(row => row.querySelector('[lang={code}]') !== null)"
    page.value(f"(() => {{ {LANGUAGE_LIST} {row}.click(); }})()")


# Checks the word for a predator in each language, that it stays in its tile, and the last line of the name.
def check_tile_texts(page, results, window):
    page.value(LAY_OUT_ALL)

    for code, kind in KIND_WORDS.items():
        choose_language(page, code)
        results.check_value(page, f"Word for a kind with its language {code} in {window}", KIND_WORD,
            [kind, code, "auto"])
        results.check_value(page, f"Word for a kind inside its tile in {code} in {window}",
            f"[{CUT_TEXTS}, {WIDE_PARTS}]", [[], []])
        page.save_screenshot(f"Word-for-a-kind-{code}-in-{window}")

    choose_language(page, WHOLE_LANGUAGE)
    results.check_value(page, f"Word for a kind in one line in {window}", lines_of(".kind-word"),
        [KIND_WORDS[WHOLE_LANGUAGE]])
    choose_language(page, NAME_LANGUAGE)
    results.check_value(page, f"Last line of a name in {window}", f"{lines_of('.member-title')}.at(-1)", LAST_LINE)
    page.value(LAY_OUT_NEAR)


# Checks the search box and the control for the order of the open list on a phone.
def check_tools(page, results, title):
    check_text_size(page, results, f"Text size of the order of {title} on a phone", ORDER)
    results.check_value(page, f"Orders of {title} whole on a phone", CUT_DROPDOWNS, [])
    page.save_screenshot(f"Tools-of-{title}-on-a-phone")


# Checks that the hint of the search box of the open list is whole in each window that the function gives the page, with
# each text size, and that it is as large as the text of the box on an upright phone with text of the usual size.
def check_hint(page, results, title, resize):
    for size, pixels in ((size, pixels) for size in PHONES for pixels in TEXT_SIZES):
        resize(*size)
        page.set_text_size(pixels)
        state = f"of {title} in a window of {size} with text of {pixels} pixels by {resize.__name__}"
        results.check_value(page, f"Hint whole {state}", IS_HINT_WHOLE, True)

        if pixels == STANDARD and size[0] < size[1]:
            results.check_value(page, f"Hint as large as the text {state}",
                f"{HINT_SIZE} === getComputedStyle({MEMBER_SEARCH}).fontSize", True)

    page.save_screenshot(f"Hint-of-{title}-by-{resize.__name__}")
    page.set_text_size(STANDARD)


# Runs the checks of this file on the page of a first visit.
def check_member_texts(page, results):
    start_without_files(page)

    with made_up_folder() as folder:
        load_game(page, results, folder, long_texts_archive(), SPAWNS)

    for title in (AREAS, SPAWNS):
        open_category(page, title, page.click_element)
        check_hint(page, results, title, page.set_size)
        page.set_size(PAGE_WIDTH, PAGE_HEIGHT)

    open_group(page, PREDATORS, page.click_element)
    check_tile_texts(page, results, "a wide window")
    page.become_phone(*LARGER_PHONE)
    check_tile_texts(page, results, "a phone")
    choose_language(page, LONG_ORDER_LANGUAGE)
    page.wait_for(f"{ORDER}.options[0].text", LONG_ORDER)
    check_tools(page, results, SPAWNS)
    check_hint(page, results, SPAWNS, page.become_phone)
    page.become_phone(*LARGER_PHONE)
    open_category(page, AREAS, page.tap_element)
    check_tools(page, results, AREAS)
    check_hint(page, results, AREAS, page.become_phone)
