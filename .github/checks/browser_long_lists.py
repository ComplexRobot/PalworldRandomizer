# The checks of the lists of areas and characters with as many of them as the real game has, in a real browser, for
# browser_subpath.py: a click shows its result at once, the browser draws only the rows near the visible part, the keys
# reach and show each row, also in a small window with large text, a row out of sight keeps the focus, and the page is
# where it was after another tab.
from statistics import median

from browser_app import SCROLL_ROOM_OF, TOLERANCE
from browser_game_data import made_up_folder, start_without_files
from browser_language_list import LANGUAGE_BUTTON, LANGUAGE_LIST
from browser_member_parts import (GROUPS, LABEL_OF, MEMBER_SWITCHES, OPEN_GROUPS, ROWS, STATE_OF, SWITCH_OF,
    group_button, group_of, load_game, open_group)
from browser_menu import tab_at
from browser_page import PAGE_HEIGHT, PAGE_WIDTH, WHEEL_DISTANCE, shown
from browser_pages import SCROLLER
from browser_randomizer_parts import AREAS, SPAWNS, control_of, open_category
from browser_randomizer_sizes import WIDE_PARTS
from browser_text_size import LARGE, STANDARD
from made_up_game_files import BOSS_PREFIX, NIGHT_PAL, PAL, SPAWNER, areas_archive, class_of, groups, spawn

# The number of areas and of characters in all, which are those of the real game, and of the made-up ones by the start
# of their symbols. areas_archive adds 7 areas and 10 characters.
AREA_COUNT = 400
CHARACTER_COUNT = 1186
MORE_PALS = 284
MORE_OTHERS = {"RAID_": 100, "GYM_": 100, "PREDATOR_": 90}
MORE_HUMANS = 318

# How many of the areas lie in each kind of place, by a word of their names.
MORE_AREAS = {"grass": 203, "dungeon": 100, "MadeUpBoss": 90}

# The largest group, and the first one.
LARGEST = "Additional Symbols"
FIRST = "Pals"

# Every so many Pals, one has a name that takes several lines.
LONG_NAME_STEP = 7
LONG_NAME = " with a long name" * 8

# The most milliseconds from a click to the picture with its result, and how many clicks the check measures. The middle
# one of them counts, because the machine can be busy with others.
MOST_MILLISECONDS = 100
CLICKS = 5
TIMES = "globalThis.browserCheckTimes"
MEASURE_CLICKS = f"""{TIMES} = [];
addEventListener('click', event => {{
    requestAnimationFrame(() => {{
        const channel = new MessageChannel();
        channel.port1.onmessage = () => {{ {TIMES}.push(performance.now() - event.timeStamp); }};
        channel.port2.postMessage(null);
    }});
}}, true);"""

# How many rows the browser draws now, and the most of them that count as near the visible part.
DRAWN = f"{MEMBER_SWITCHES}.filter(control => control.checkVisibility({{ contentVisibilityAuto: true }})).length"
MOST_DRAWN = 160

# The place of the element with the focus among the switches of the members, and whether the part of the page that shows
# holds it with room for the ring.
ACTIVE = "document.activeElement"
FOCUSED_ROW = f"{MEMBER_SWITCHES}.indexOf({ACTIVE})"
RING_ROOM = 4
IS_SHOWN = f"""(() => {{
    const [area, box] = [{SCROLLER}, {ACTIVE}].map(part => part.getBoundingClientRect());
    const [above, below] = [box.top - area.top, area.bottom - box.bottom];
    return Math.min(above, below) >= {RING_ROOM} - {TOLERANCE};
}})()"""

# The small window with large text, how many rows the keys go through there, and how many presses follow with no pause.
SMALL_WINDOW = (480, 360)
SMALL_STEPS = 40
QUICK_PRESSES = 15


# The archive with as many areas and characters as the real game.
def long_archive():
    pal = {"IsPal": 1, "Rarity": 1}
    names = [f"{PAL}{number}" for number in range(2, MORE_PALS + 2)]
    pals = {name: {**pal, "ZukanIndex": number} for number, name in enumerate(names, 5)}
    bosses = {f"{BOSS_PREFIX}{name}": {**pal, "IsBoss": 1} for name in names}
    others = {f"{start}{name}": {**pal, "IsBoss": 1} for start, count in MORE_OTHERS.items()
        for name in names[:count]}
    humans = {f"MadeUpVisitor{number}": {} for number in range(MORE_HUMANS)}
    spawner = (class_of(SPAWNER), groups((10, [spawn(PAL)]), (5, [spawn(NIGHT_PAL)])))
    areas = {f"Spawner/BP_PalSpawner_Sheets_{word}_{number}": spawner for word, count in MORE_AREAS.items()
        for number in range(count)}
    texts = {f"PAL_NAME_{name}": f"{name} of the check{LONG_NAME if number % LONG_NAME_STEP == 0 else ''}"
        for number, name in enumerate(names)}
    return areas_archive(pals | bosses | others, humans, areas, more_names=texts)


# Opens every group of the category, from the last one up, so that each button stays where it is until its click.
def open_all(page):
    labels = page.value(f"{GROUPS}.map({LABEL_OF})")

    for label in reversed(labels):
        if page.value(f"{group_button(label)} !== null && !{OPEN_GROUPS}.includes({LABEL_OF}({group_of(label)}))"):
            open_group(page, label, page.click_element)


# Checks under the name that the middle one of several clicks on the element shows its result in time.
def check_click_time(page, results, name, element):
    shown(page, element)

    for _ in range(CLICKS):
        count = page.value(f"{TIMES}.length")
        page.click_element(element)
        page.wait_for(f"{TIMES}.length", count + 1)

    times = page.value(f"{TIMES}.slice(-{CLICKS})")
    results.check(f"{name} within {MOST_MILLISECONDS} ms", median(times) <= MOST_MILLISECONDS,
        f"the clicks took {[round(time) for time in times]} ms")


# Checks the times of the clicks on a group button and, with every group open, on switches in each category.
def check_click_times(page, results):
    page.value(MEASURE_CLICKS)

    for title, count, label in ((AREAS, AREA_COUNT, "Overworld Pals"), (SPAWNS, CHARACTER_COUNT, LARGEST)):
        open_category(page, title, page.click_element)
        check_click_time(page, results, f"The largest group of {title} opened and closed", group_button(label))
        open_all(page)
        results.check_value(page, f"Members of {title}", f"{ROWS}.length", count)
        check_click_time(page, results, f"The switch of the largest group of {title}", control_of(label))
        rows = f"{group_of(label)}.querySelectorAll('.member-row')"
        check_click_time(page, results, f"The switch of a member of {title}", f"{SWITCH_OF}({rows}[100])")


# Checks at the top, in the middle and at the end of the page that the browser draws only the rows near what shows.
def check_drawn_rows(page, results):
    for place in (0, 0.5, 1):
        page.value(f"{SCROLLER}.scrollTop = {SCROLL_ROOM_OF}({SCROLLER}) * {place}")
        drawn = page.waits_for(f"0 < {DRAWN} && {DRAWN} < {MOST_DRAWN}", True)
        results.check(f"Only near rows drawn at {place} of the page", drawn, f"{page.value(DRAWN)} rows are drawn")


# Presses the key as often as told from the switch of the member at the place, each time with a look at the focus, and
# then several times without one. Checks that it goes to the next row each time and that the row shows.
def check_key(page, results, key, first, steps, state):
    way = 1 if key in ("ArrowDown", "Tab") else -1
    page.value(f"{MEMBER_SWITCHES}[{first}].focus()")
    wrong = []

    for step in range(1, steps + 1):
        page.press_key(key)
        place, is_shown = page.value(f"[{FOCUSED_ROW}, {IS_SHOWN}]")

        if place != first + step * way or not (is_shown or page.waits_for(IS_SHOWN, True, 1)):
            wrong.append((step, place, is_shown))

    results.check(f"Rows reached and shown by {key} {state}", not wrong, f"wrong of {steps} presses: {wrong[:5]}")

    for _ in range(QUICK_PRESSES):
        page.press_key(key)

    results.check_value(page, f"Row shown after quick presses of {key} {state}", IS_SHOWN, True)


# Checks the keys through a whole group in a wide window, and through some rows in a small one with large text, where
# nothing is wider than the page.
def check_keys(page, results):
    whole = page.value(f"{group_of(FIRST)}.querySelectorAll('.member-row').length")
    check_key(page, results, "ArrowDown", 0, whole - QUICK_PRESSES - 1, "in a wide window")
    check_key(page, results, "ArrowUp", whole - 1, whole - QUICK_PRESSES - 1, "in a wide window")
    check_key(page, results, "Tab", 0, SMALL_STEPS, "in a wide window")
    page.set_text_size(LARGE)
    page.set_size(*SMALL_WINDOW)
    check_key(page, results, "ArrowDown", 0, SMALL_STEPS, "in a small window")
    check_key(page, results, "ArrowUp", whole - 1, SMALL_STEPS, "in a small window")
    check_key(page, results, "Tab", 0, SMALL_STEPS, "in a small window")
    results.check_value(page, "Nothing wider than a small window", WIDE_PARTS, [])
    page.save_screenshot("Long-lists-small")
    page.set_text_size(STANDARD)
    page.set_size(PAGE_WIDTH, PAGE_HEIGHT)


# Checks that a row out of sight keeps the focus, also when its name changes with the language, and still takes a key.
def check_kept_focus(page, results):
    page.value(f"(globalThis.browserCheckRow = {MEMBER_SWITCHES}[5]).focus({{ focusVisible: true }})")
    page.turn_wheel(page.area_of(SCROLLER).center, WHEEL_DISTANCE)
    page.wait_for(f"{SCROLLER}.scrollTop > {PAGE_HEIGHT}", True)
    before = page.value(f"{STATE_OF}({ACTIVE})")
    title = page.value(f"{ACTIVE}.ariaLabel")
    page.value(f"(() => {{ {LANGUAGE_LIST} rows[1].click(); }})()")
    page.wait_for(f"browserCheckRow.ariaLabel !== {title!r}", True)
    results.check_value(page, "Focus of a row out of sight in another language", f"{ACTIVE} === browserCheckRow", True)
    page.press_key("Space")
    results.check_value(page, "Key taken by a row out of sight", f"{STATE_OF}(browserCheckRow)",
        "off" if before == "on" else "on")
    page.value(f"(() => {{ {LANGUAGE_LIST} rows[0].click(); }})()")
    page.wait_for(f"{LANGUAGE_BUTTON} !== null && browserCheckRow.ariaLabel", title)


# Checks that the page is where it was after a look at another tab.
def check_kept_place(page, results):
    page.value(f"{SCROLLER}.scrollTop = {SCROLL_ROOM_OF}({SCROLLER}) / 2")
    page.wait_for(f"{DRAWN} > 0", True)
    row = f"{ROWS}.findIndex(row => row.getBoundingClientRect().top > {PAGE_HEIGHT} / 2)"
    before = page.value(row)
    page.click_element(tab_at(0))
    page.click_element(tab_at(1))
    results.check_value(page, "Row in the middle after another tab", row, before)


# Runs the checks of this file on the page of a first visit.
def check_long_lists(page, results):
    start_without_files(page)

    with made_up_folder() as folder:
        load_game(page, results, folder, long_archive(), AREAS)

    page.emulate_focus()
    check_click_times(page, results)
    check_drawn_rows(page, results)
    check_keys(page, results)
    check_kept_focus(page, results)
    check_kept_place(page, results)
