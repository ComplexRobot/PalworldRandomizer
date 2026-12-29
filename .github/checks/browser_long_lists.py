# The checks of the lists of areas and characters with as many of them as the real game has, in a real browser, for
# browser_subpath.py: a click shows its result at once, also one on an order, on a filter and on the box for all that
# show, the tiles stand beside each other and wrap, the page reads only
# the icons near the visible part, the keys reach and show each tile, also in a small window with large text, a tile out
# of sight keeps the focus, and the page is where it was after another tab. Each list also has its groups, its order,
# its filters and its place again after the other one.
from statistics import median

from browser_app import SCROLL_ROOM_OF, TOLERANCE
from browser_category_parts import CATEGORIES, categories_with, category_button
from browser_game_data import made_up_folder, start_without_files
from browser_game_lists import AREA_COUNT, CHARACTER_COUNT
from browser_game_note import RANDOMIZER_PLACE, SETUP_PLACE
from browser_language_list import LANGUAGE_BUTTON, SPANISH_CODE, choose_language
from browser_member_filters import (LAYOUT, LONG_NAME, LOW_RANGE, REVERSE, SWITCHES, click_value, remove_all,
    show_filters, value_box)
from browser_member_parts import (GROUPS, HAS_ICON_PICTURE, LABEL_OF, LAY_OUT_ALL, LAY_OUT_NEAR, OPEN_GROUPS, STATE_OF,
    TILES, group_button, group_of, group_state, load_game, member_tile, press_group, reached, theme_words)
from browser_menu import tab_at
from browser_page import NEXT_DRAWN, PAGE_HEIGHT, PAGE_WIDTH, WHEEL_DISTANCE, shown
from browser_pages import SCROLLER
from browser_randomizer_categories import FRAMES, NOTE_FRAMES
from browser_randomizer_parts import AREAS, CATEGORY, SPAWNS, control_of, open_category
from browser_randomizer_sizes import WIDE_PARTS
from browser_text_size import LARGE, LARGER_PHONE, STANDARD
from desktop.least_window import LEAST_SIZE
from made_up_game_files import (BOSS_PREFIX, NIGHT_PAL, PAL, PAL_ELEMENTS, SPAWNER, areas_archive, class_of, groups,
    own_icons, spawn)

# The number of the made-up characters by the start of their symbols. With the 10 that areas_archive adds, they are
# CHARACTER_COUNT.
MORE_PALS = 284
MORE_OTHERS = {"RAID_": 100, "GYM_": 100, "PREDATOR_": 90}
MORE_HUMANS = 318

# How many of the areas lie in each kind of place, by a word of their names. With the area of Lamball At Start and the 7
# that areas_archive adds, they are AREA_COUNT.
MORE_AREAS = {"grass": 202, "dungeon": 100, "MadeUpBoss": 90}

# The largest group of areas and of characters, and the first group of characters.
OVERWORLD = "Overworld Pals"
LARGEST = "Additional Symbols"
FIRST = "Pals"

# Every so many Pals, one has a name that takes several lines.
LONG_NAME_STEP = 7

# The function that calls the given one once the browser has drawn the next frame.
AFTER_FRAME = """(act => requestAnimationFrame(() => {
    const channel = new MessageChannel();
    channel.port1.onmessage = act;
    channel.port2.postMessage(null);
}))"""

# The most milliseconds from a click to the picture with its result, and from one on a category to the picture of its
# whole list, and how many clicks the check measures. The middle one of them counts, because the machine can be busy
# with others.
MOST_MILLISECONDS = 100
MOST_OPENING = 300
CLICKS = 5
TIMES = "globalThis.browserCheckTimes"
MEASURE_CLICKS = f"""{TIMES} = [];
addEventListener('click', event => {{
    const place = {TIMES}.push(null) - 1;
    {AFTER_FRAME}(() => {{ {TIMES}[place] = performance.now() - event.timeStamp; }});
}}, true);"""

# Clicks the element, and gives the milliseconds until the picture with another number of tiles, another first tile or
# another state of it, which it awaits for MOST_WAITING at most.
MOST_WAITING = 5000
LOOK = f"{TILES}.length + {TILES}[0].textContent + {STATE_OF}({TILES}[0])"
CHANGE_TIME = f"""(async element => {{
    const before = {LOOK};
    const start = performance.now();
    element.click();

    do {{
        await new Promise({AFTER_FRAME});
    }} while ({LOOK} === before && performance.now() - start < {MOST_WAITING});

    return performance.now() - start;
}})"""

# The place of the tile in the largest group of a category that the checks click, and that of the tile that keeps the
# focus out of sight.
CLICKED_PLACE = 100
WATCHED_PLACE = 5

# How many tiles have a part for a picture now, and the most of them that count as near the visible part.
ICONS = f"{TILES}.filter(tile => tile.querySelector('.member-icon > .game-icon') !== null).length"
MOST_ICONS = 300

# The function that tells whether the place of the tile lies in the part of the page that shows, or as far from it as
# the given share of its height.
IS_IN_VIEW = f"""((tile, share) => {{
    const [area, box] = [{SCROLLER}, tile.parentElement].map(part => part.getBoundingClientRect());
    const room = area.height * share;
    return box.bottom > area.top - room && box.top < area.bottom + room;
}})"""

# Scrolls the page from the top as fast as told in pixels each second, and back, and gives for each way the share of the
# tiles that showed no picture, over all drawn frames.
SCROLL_SPEED = 2000
SCROLL_LENGTH = 5000
MOST_EMPTY = 0.2
EMPTY_WHILE_SCROLLING = f"""(async () => {{
    const [scroller, tiles, shares] = [{SCROLLER}, {TILES}, []];

    for (const start of [0, {SCROLL_LENGTH}]) {{
        const begin = performance.now();
        const counts = [];
        let moved = 0;

        while (moved < {SCROLL_LENGTH}) {{
            await new Promise(done => requestAnimationFrame(done));
            moved = (performance.now() - begin) / 1000 * {SCROLL_SPEED};
            scroller.scrollTop = Math.abs(start - moved);
            const shown = tiles.filter(tile => {IS_IN_VIEW}(tile, 0));
            counts.push(shown.length === 0 ? 0 : shown.filter(tile => !{HAS_ICON_PICTURE}(tile)).length / shown.length);
        }}

        shares.push(counts.reduce((sum, count) => sum + count, 0) / counts.length);
    }}

    return shares;
}})()"""

# How many tiles stand beside each other, and how many times the height of the page the first group fills.
COLUMNS = f"""(tops => tops.filter(top => top === tops[0]).length)(
    {TILES}.map(tile => tile.getBoundingClientRect().top))"""
SCREENS = (f"{group_of(FIRST)}.querySelector('.tile-grid').getBoundingClientRect().height"
    f" / {SCROLLER}.clientHeight")

# The number of characters beside each other in the wide window and on a phone, and of areas there. Each long name
# makes its line higher, so that the made-up Pals fill more than the five screens of the real ones.
WIDE_COLUMNS = 9
PHONE_COLUMNS = 3
AREA_COLUMNS = {PAGE_WIDTH: 5, LARGER_PHONE[0]: 2}
MOST_SCREENS = 8

# The words in the names without spaces that stand in several lines although one line has the room.
BROKEN_PARTS = f"""{TILES}.flatMap(tile => [...tile.querySelectorAll('.member-title, .member-symbol')])
    .filter(name => !name.textContent.includes(' ')).flatMap(name => [...name.childNodes].map(part => {{
        const range = document.createRange();
        range.selectNodeContents(part);
        const lines = [...range.getClientRects()];
        const width = lines.reduce((sum, line) => sum + line.width, 0);
        const {{ paddingLeft, paddingRight }} = getComputedStyle(name.parentElement);
        const room = name.parentElement.clientWidth - Number.parseFloat(paddingLeft) - Number.parseFloat(paddingRight);
        return part.nodeType === Node.TEXT_NODE && lines.length > 1 && width < room ? part.data : null;
    }})).filter(part => part !== null)"""

# The area that Lamball At Start leaves as it is, what its tile tells, and the colors of a tile and of its tick box.
KEPT_AREA = "green_A_SheepBall"
KEPT_TILE = member_tile(KEPT_AREA)
REASON = "Unchanged by Lamball At Start"
KEPT_STATE = f"""[{KEPT_TILE}.disabled, {STATE_OF}({KEPT_TILE}),
    {KEPT_TILE}.querySelector('.member-reason').textContent,
    document.getElementById({KEPT_TILE}.getAttribute('aria-describedby')).textContent]"""
COLORS_OF = "(tile => [getComputedStyle(tile).color, getComputedStyle(tile, '::before').borderTopColor])"

# The place of the element with the focus among the tiles, the room above it, below it and beside it in the part of the
# page that shows, and whether this is enough for the ring. A tile that is as high as this part or higher has to fill it
# up to the margin of the scrolling.
ACTIVE = "document.activeElement"
FOCUSED_TILE = f"{TILES}.indexOf({ACTIVE})"
RING_ROOM = 3
SCROLL_MARGIN = 4
ROOMS = f"""(() => {{
    const [area, box] = [{SCROLLER}, {ACTIVE}].map(part => part.getBoundingClientRect());
    return [box.top - area.top, area.bottom - box.bottom, Math.min(box.left - area.left, area.right - box.right)];
}})()"""
IS_SHOWN = f"""(([above, below, beside]) => {{
    const isWhole = Math.min(above, below) >= {RING_ROOM} - {TOLERANCE};
    const fills = above + below < 2 * {SCROLL_MARGIN} && Math.max(above, below) <= {SCROLL_MARGIN} + {TOLERANCE};
    return beside >= {RING_ROOM} - {TOLERANCE} && (isWhole || fills);
}})({ROOMS})"""

# The first tile in the lower half of the page. And what a list shows of what the user did with it: its layout, how far
# it is scrolled down, and this tile.
MIDDLE_TILE = f"{TILES}.find(tile => tile.getBoundingClientRect().top > {PAGE_HEIGHT} / 2)?.ariaLabel"
KEPT_LIST = f"[{LAYOUT}, {SCROLLER}.scrollTop, {MIDDLE_TILE}]"

# The tile that has the focus, which the check keeps in the page.
WATCHED_TILE = "globalThis.browserCheckTile"

# Whether the browser still lays out the tiles far from the view, as it does at the first drawing of a category.
LAYS_OUT_ALL = f"{CATEGORY}.querySelector('[data-lays-out-all]') !== null"

# How many tiles the keys go through in a small window with large text, and how many presses follow with no pause.
SMALL_STEPS = 40
QUICK_PRESSES = 15


# The archive with as many areas and characters as the real game. Each made-up Pal has an icon of its own.
def long_archive():
    pal, boss = {"IsPal": 1}, {"IsBoss": 1, "ZukanIndex": 0}
    names = [f"{PAL}{number}" for number in range(2, MORE_PALS + 2)]
    pals = {name: {**pal, "ZukanIndex": number, "Rarity": 1 + number % 2, **PAL_ELEMENTS}
        for number, name in enumerate(names, 5)}
    bosses = {f"{BOSS_PREFIX}{name}": {**pals[name], **boss} for name in names}
    others = {f"{start}{name}": {**pals[name], **boss} for start, count in MORE_OTHERS.items()
        for name in names[:count]}
    humans = {f"MadeUpVisitor{number}": {} for number in range(MORE_HUMANS)}
    spawner = (class_of(SPAWNER), groups((10, [spawn(PAL)]), (5, [spawn(NIGHT_PAL)])))
    areas = {f"Spawner/BP_PalSpawner_Sheets_{word}_{number}": spawner for word, count in MORE_AREAS.items()
        for number in range(count)} | {f"Spawner/BP_PalSpawner_Sheets_{KEPT_AREA}": spawner}
    texts = {f"PAL_NAME_{name}": f"{name} of the check{LONG_NAME if number % LONG_NAME_STEP == 0 else ''}"
        for number, name in enumerate(names)}
    return areas_archive(pals | bosses | others, humans, areas, own_icons(names), texts)


# Opens every group of the category, from the last one up, so that each button stays where it is until its click.
def open_all(page):
    labels = page.value(f"{GROUPS}.map({LABEL_OF})")

    for label in reversed(labels):
        if page.value(f"{group_button(label)} !== null && !{OPEN_GROUPS}.includes({LABEL_OF}({group_of(label)}))"):
            press_group(page, label, page.click_element)


# Clicks the element, and waits until the page has the time to the picture with the result. The time of a click before
# this one can still be missing then, because each click has its own place.
def click_timed(page, element):
    place = page.value(f"{TIMES}.length")
    page.click_element(element)
    page.wait_for(f"typeof {TIMES}[{place}]", "number")


# Checks under the name that the middle one of several clicks on the element shows its result in time.
def check_click_time(page, results, name, element):
    shown(page, element)

    for _ in range(CLICKS):
        click_timed(page, element)

    times = page.value(f"{TIMES}.slice(-{CLICKS})")
    results.check(f"{name} within {MOST_MILLISECONDS} ms", median(times) <= MOST_MILLISECONDS,
        f"the clicks took {[round(time) for time in times]} ms")


# Checks the times of the clicks on a group button and, with every group open, on switches in each category.
def check_click_times(page, results):
    page.value(MEASURE_CLICKS)

    for title, count, label in ((AREAS, AREA_COUNT, OVERWORLD), (SPAWNS, CHARACTER_COUNT, LARGEST)):
        click_timed(page, category_button(title))
        page.wait_for(CATEGORIES, categories_with(title))
        check_click_time(page, results, f"The largest group of {title} opened and closed", group_button(label))
        open_all(page)
        results.check_value(page, f"Members of {title}", f"{TILES}.length", count)
        check_click_time(page, results, f"The switch of the largest group of {title}", control_of(label))
        check_click_time(page, results, f"The tile of a member of {title}",
            f"{group_of(label)}.querySelectorAll('.member-tile')[{CLICKED_PLACE}]")

        if title == AREAS:
            check_areas(page, results)
        else:
            check_change_times(page, results)


# Checks with every group open the times of the other order, of a filter that half of the Pals match, and of the tick
# box that turns all members that show off and on.
def check_change_times(page, results):
    show_filters(page, True)
    page.value(f"{SCROLLER}.scrollTop = 0")
    rarity = value_box("2")
    changes = [("The order turned around", REVERSE, REVERSE),
        ("A value of a filter included, excluded and left alone", rarity, rarity, rarity)]

    for name, *elements in changes:
        check_change_time(page, results, name, elements)

    page.value(f"{rarity}.click()")
    page.wait_for(f"{SWITCHES}.length", 1)
    check_change_time(page, results, "All shown members turned off and on", [f"{SWITCHES}[0]"] * 2)
    page.value(f"{rarity}.click()")
    page.value(f"{rarity}.click()")
    page.wait_for(f"{TILES}.length", CHARACTER_COUNT)
    show_filters(page, False)


# Checks under the name that the middle one of several clicks on the elements by turns shows its result in time.
def check_change_time(page, results, name, elements):
    times = [page.value(f"{CHANGE_TIME}({element})") for element in elements * CLICKS]
    results.check(f"{name} within {MOST_MILLISECONDS} ms",
        all(median(times[start::len(elements)]) <= MOST_MILLISECONDS for start in range(len(elements))),
        f"the clicks took {[round(time) for time in times]} ms")


# Checks at the top, in the middle and at the end of the page that it holds only the icons near what shows, already
# before they show, and that most icons show while the page scrolls.
def check_icons(page, results):
    for place in (0, 0.5, 1):
        page.value(f"{SCROLLER}.scrollTop = {SCROLL_ROOM_OF}({SCROLLER}) * {place}")
        is_near = page.waits_for(f"0 < {ICONS} && {ICONS} < {MOST_ICONS}", True)
        results.check(f"Only near icons at {place} of the page", is_near, f"{page.value(ICONS)} tiles have an icon")
        results.check_value(page, f"Icons ready half a page before they show at {place} of the page",
            f"{TILES}.filter(tile => {IS_IN_VIEW}(tile, 0.5) && !{HAS_ICON_PICTURE}(tile)).length", 0)

    shares = page.value(EMPTY_WHILE_SCROLLING)
    results.check("Icons while the page scrolls down and up", max(shares) <= MOST_EMPTY,
        f"on average, these shares of the tiles that showed had no picture: {[round(share, 3) for share in shares]}")


# Checks that the characters stand beside each other in the wide window and on a phone, where nothing is wider than the
# page, and that their names wrap between the words in them.
def check_grid(page, results):
    for size, count in (((PAGE_WIDTH, PAGE_HEIGHT), WIDE_COLUMNS), (LARGER_PHONE, PHONE_COLUMNS)):
        page.set_size(*size)
        results.check_value(page, f"Characters beside each other in a window of {size}", COLUMNS, count)
        results.check_value(page, f"Words whole in the names in a window of {size}", BROKEN_PARTS, [])
        results.check_value(page, f"Nothing wider than a window of {size}", WIDE_PARTS, [])
        page.save_screenshot(f"Long-lists-{size[0]}")

    page.set_size(PAGE_WIDTH, PAGE_HEIGHT)
    page.wait_for(COLUMNS, WIDE_COLUMNS)
    screens = page.value(SCREENS)
    results.check("Height of the first group", screens <= MOST_SCREENS, f"it fills {screens:.1f} screens")


# Checks that the areas stand beside each other, and that the one of Lamball At Start is gray, shows an empty box while
# its group is on and says why, also in a contrast theme.
def check_areas(page, results):
    for width, count in AREA_COLUMNS.items():
        page.set_size(width, PAGE_HEIGHT)
        results.check_value(page, f"Areas beside each other in a window {width} wide", COLUMNS, count)

    page.set_size(PAGE_WIDTH, PAGE_HEIGHT)
    page.wait_for(COLUMNS, AREA_COLUMNS[PAGE_WIDTH])
    page.click_element(shown(page, control_of(OVERWORLD)))
    page.wait_for(group_state(OVERWORLD), "on")
    results.check_value(page, "State and reason in the tile of the area of Lamball At Start", KEPT_STATE,
        [True, "off", REASON, REASON])

    for has_theme in (False, True):
        page.emulate_contrast_theme(has_theme)
        kept, other = page.value(f"[{KEPT_TILE}, {TILES}.find(tile => !tile.disabled)].map({COLORS_OF})")
        results.check(f"Colors of a disabled area {theme_words(has_theme)}",
            all(gray != usual for gray, usual in zip(kept, other, strict=True)), f"{kept} beside {other}")

    page.emulate_contrast_theme(False)


# Presses the key as often as told from the tile at the place, each time with a look at the focus, and then several
# times without one. Checks that it goes to the next tile in its direction each time and that the tile shows.
def check_key(page, results, key, first, steps, state):
    columns = page.value(COLUMNS)
    way = {"ArrowUp": -columns, "ArrowDown": columns, "ArrowLeft": -1}.get(key, 1)
    page.value(f"{TILES}[{first}].focus()")
    wrong = []

    for step in range(1, steps + 1):
        page.press_key(key)
        place, is_shown = page.value(f"[{FOCUSED_TILE}, {IS_SHOWN}]")

        if place != first + step * way or not (is_shown or page.waits_for(IS_SHOWN, True, 1)):
            wrong.append((step, place, page.value(ROOMS)))

    results.check(f"Tiles reached and shown by {key} {state}", not wrong, f"wrong of {steps} presses: {wrong[:5]}")

    for _ in range(QUICK_PRESSES):
        page.press_key(key)

    results.check_value(page, f"Tile shown after quick presses of {key} {state}", IS_SHOWN, True)


# Checks the keys through a whole group in a wide window, and through some tiles in a small one with large text, where
# nothing is wider than the page.
def check_keys(page, results):
    last = page.value(f"{group_of(FIRST)}.querySelectorAll('.member-tile').length") - 1
    lines = last // page.value(COLUMNS) - QUICK_PRESSES
    check_key(page, results, "ArrowDown", 0, lines, "in a wide window")
    check_key(page, results, "ArrowUp", last, lines, "in a wide window")
    check_key(page, results, "ArrowRight", 0, last - QUICK_PRESSES, "in a wide window")

    for key, first in (("ArrowLeft", last), ("Tab", 0)):
        check_key(page, results, key, first, SMALL_STEPS, "in a wide window")

    page.set_text_size(LARGE)
    page.set_size(*LEAST_SIZE)

    for key, first in (("ArrowDown", 0), ("ArrowUp", last), ("ArrowRight", 0), ("ArrowLeft", last), ("Tab", 0)):
        check_key(page, results, key, first, SMALL_STEPS, "in a small window")

    results.check_value(page, "Nothing wider than a small window", WIDE_PARTS, [])
    page.save_screenshot("Long-lists-small")
    page.set_text_size(STANDARD)
    page.set_size(PAGE_WIDTH, PAGE_HEIGHT)


# Checks that a tile out of sight keeps the focus, also when its name changes with the language, and still takes a key.
def check_kept_focus(page, results):
    page.value(f"({WATCHED_TILE} = {TILES}[{WATCHED_PLACE}]).focus({{ focusVisible: true }})")
    page.turn_wheel(page.area_of(SCROLLER).center, WHEEL_DISTANCE)
    page.wait_for(f"{SCROLLER}.scrollTop > {PAGE_HEIGHT}", True)
    before = page.value(f"{STATE_OF}({ACTIVE})")
    title = page.value(f"{ACTIVE}.ariaLabel")
    choose_language(page, SPANISH_CODE)
    page.wait_for(f"{WATCHED_TILE}.ariaLabel !== {title!r}", True)
    results.check_value(page, "Focus of a tile out of sight in another language",
        f"{ACTIVE} === {WATCHED_TILE}", True)
    page.press_key("Space")
    results.check_value(page, "Key taken by a tile out of sight", f"{STATE_OF}({WATCHED_TILE})",
        "off" if before == "on" else "on")
    choose_language(page, "en")
    page.wait_for(f"{LANGUAGE_BUTTON} !== null && {WATCHED_TILE}.ariaLabel", title)


# Checks that the page has its full height at once after another category, before the user scrolled through it.
def check_whole_height(page, results):
    open_category(page, AREAS, page.click_element)
    open_category(page, SPAWNS, page.click_element)
    first = page.value(f"{SCROLLER}.scrollHeight")
    page.value(LAY_OUT_ALL)
    whole = page.value(f"{SCROLLER}.scrollHeight")
    page.value(LAY_OUT_NEAR)
    results.check("Full height at once after another category", abs(first - whole) <= TOLERANCE,
        f"the page is {first} pixels high at first, and {whole} with all tiles laid out")


# Checks that the page is where it was after a look at another tab.
def check_kept_place(page, results):
    page.value(f"{SCROLLER}.scrollTop = {SCROLL_ROOM_OF}({SCROLLER}) / 2")
    tile = f"{TILES}.findIndex(tile => tile.getBoundingClientRect().top > {PAGE_HEIGHT} / 2)"
    before = page.value(tile)
    page.click_element(tab_at(SETUP_PLACE))
    page.click_element(tab_at(RANDOMIZER_PLACE))
    results.check_value(page, "Tile in the middle after another tab", tile, before)


# Opens the group with the label anew and closes the last open one in the category that shows. Then turns the order
# around, chooses the value of a filter, closes the last group with a match, and scrolls far down. Gives the groups that
# were open before the filter, and what the list then shows.
def arrange_list(page, label, value):
    last = page.value(OPEN_GROUPS)[-1]

    for group, is_open in ((label, False), (label, True), (last, False)):
        press_group(page, group, page.click_element, is_open)

    opened = page.value(OPEN_GROUPS)
    page.click_element(reached(page, REVERSE))
    show_filters(page, True)
    click_value(page, value)
    press_group(page, page.value(OPEN_GROUPS)[-1], page.click_element, is_open=False)
    page.value(f"{SCROLLER}.scrollTop = Math.round({SCROLL_ROOM_OF}({SCROLLER}) / 2)")
    page.wait_for(f"{SCROLLER}.scrollTop > {PAGE_HEIGHT}", True)
    page.value(NEXT_DRAWN)
    return opened, page.value(KEPT_LIST)


# Checks that the list of the areas and that of the characters, each arranged in its own way, show all of it again after
# a look at the other one, already in their first frame, and have the same groups open once the filter is gone.
def check_kept_lists(page, results):
    kept = {}

    for title, label, value in ((AREAS, OVERWORLD, LOW_RANGE), (SPAWNS, FIRST, "2")):
        open_category(page, title, page.click_element)
        page.wait_for(LAYS_OUT_ALL, False)
        kept[title] = arrange_list(page, label, value)

    page.value(NOTE_FRAMES)

    for title in (AREAS, SPAWNS):
        open_category(page, title, page.click_element)
        page.wait_for(LAYS_OUT_ALL, False)
        page.value(NEXT_DRAWN)
        results.check_value(page, f"List of {title} as the user left it after the other one", KEPT_LIST, kept[title][1])

    results.check_value(page, "No frame with a list elsewhere", FRAMES,
        [[title, kept[title][1][1]] for title in (SPAWNS, AREAS)])

    for title in (AREAS, SPAWNS):
        open_category(page, title, page.click_element)
        remove_all(page)
        results.check_value(page, f"Groups of {title} open as before the filter", OPEN_GROUPS, kept[title][0])


# Checks with both lists kept and every group open that each of them opens again in time, and that the switch of the
# largest group and the tile of a member in the first one show their results in time beside the other one.
def check_times_of_both(page, results):
    titles = (AREAS, SPAWNS)

    for title in titles * CLICKS:
        click_timed(page, category_button(title))

    times = page.value(f"{TIMES}.slice(-{CLICKS * len(titles)})")

    for start, title in enumerate(titles):
        opening = times[start::len(titles)]
        results.check(f"{title} opened again within {MOST_OPENING} ms", median(opening) <= MOST_OPENING,
            f"the clicks took {[round(time) for time in opening]} ms")

    click_timed(page, category_button(AREAS))
    check_click_time(page, results, "The switch of a group beside another kept list", control_of(OVERWORLD))
    check_click_time(page, results, "The tile of a member beside another kept list",
        f"{group_of(OVERWORLD)}.querySelectorAll('.member-tile')[{CLICKED_PLACE}]")
    click_timed(page, category_button(SPAWNS))


# Runs the checks of this file on the page of a first visit.
def check_long_lists(page, results):
    start_without_files(page)

    with made_up_folder() as folder:
        load_game(page, results, folder, long_archive(), AREAS)

    page.emulate_focus()
    check_click_times(page, results)
    check_times_of_both(page, results)
    check_icons(page, results)
    check_grid(page, results)
    check_keys(page, results)
    check_kept_focus(page, results)
    check_whole_height(page, results)
    check_kept_place(page, results)
    check_kept_lists(page, results)
