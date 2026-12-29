# What .NET tells the page about the game that it loaded, as a script of the tests hears it. The script runs in the page
# before the app and hears each message that the app reads with JSON.parse.
from collections.abc import Sequence

from made_up_game_files import ASSETS, ELEMENT_NAMES, HUMAN, NAMES, PAL, PAL_ELEMENTS, object_name, word

# The games that .NET told the page of: the lists of each, and the most milliseconds for which the page stood still from
# the last look at the clock before the message until some looks after it.
TOLD_GAMES = "globalThis.toldGames"

# The milliseconds between two looks at the clock, and those after the message in which the page still works on it.
LOOK_MILLISECONDS = 5
WORK_MILLISECONDS = 500

# Runs in the page before the app.
RECORD_GAMES = f"""{{
    const parse = JSON.parse;
    const working = [];
    let last = performance.now();
    {TOLD_GAMES} = [];
    JSON.parse = (text, ...options) => {{
        const value = parse(text, ...options);

        if (value?.Kind === "Ready") {{
            working.push({{ lists: value.Lists, told: performance.now(), pause: 0 }});
        }}

        return value;
    }};
    setInterval(() => {{
        const now = performance.now();
        const pause = now - last;
        last = now;
        working.forEach(game => {{
            game.pause = Math.max(game.pause, pause);
        }});

        while (working.length > 0 && now - working[0].told > {WORK_MILLISECONDS}) {{
            {TOLD_GAMES}.push(working.shift());
        }}
    }}, {LOOK_MILLISECONDS});
}}
"""

# The languages whose names the tests look at.
LANGUAGES = ("en", "de", "ja")

# The symbol of each character of the last game with its names in LANGUAGES, null where it has none.
TOLD_NAMES = f"""(lists => lists.Characters.map(character => [
    character.Symbol, ...{list(LANGUAGES)}.map(language =>
        lists.Texts[lists.Names[character.Names][lists.Languages.indexOf(language)]] ?? null),
]))({TOLD_GAMES}.at(-1).lists)"""

# The same for the made-up archive. The human has no name in German.
EXPECTED_NAMES: Sequence[object] = [[PAL, *(NAMES[folder][0] for folder in ("en", "de", None))],
    [HUMAN, NAMES["en"][1], None, NAMES[None][1]]]

# What the last game tells for the sorting and the filters: two words that German has and Dutch takes from English, a
# word that German takes from English too, one that no language of these has, the element types of the first character,
# the rows of levels of each area with the places of its characters, and the name of the file of the symbol for an
# alpha.
TOLD_FACTS = f"""(lists => [
    lists.Words.de.Alpha, lists.Words.nl.Alpha, lists.Words.de.TowerBoss, lists.Words.en.Level,
    lists.Characters[0].Elements.map(place => lists.ElementTypes[place].Name),
    lists.Areas.map(area => [area.Levels, area.Characters]),
    lists.AlphaIcon.replace(/.*[^A-Za-z_.]/, ""),
])({TOLD_GAMES}.at(-1).lists)"""

# The same for the made-up archive, whose areas are a cage, an area of the field and an egg.
EXPECTED_FACTS: Sequence[object] = [word("Alpha", "de"), word("Alpha", "en"), word("TowerBoss", "en"), None,
    [ELEMENT_NAMES[place] for place in PAL_ELEMENTS.values()], [[[[3, 4]], [0]], [[[5, 7]], [0, 1]], [[], [0]]],
    f"{object_name(ASSETS['AlphaSymbol'])}.png"]
