# What .NET tells the page about the game that it loaded, as a script of the tests hears it. The script runs in the page
# before the app and hears each message that the app reads with JSON.parse.
from made_up_game_files import HUMAN, NAMES, PAL

# The games that .NET told the page of: the lists of each, and the most milliseconds for which the page stood still from
# the last look at the clock before the message until some looks after it, or null before that.
TOLD_GAMES = "globalThis.toldGames"

# The milliseconds between two looks at the clock, and those after the message in which the page still works on it.
LOOK_MILLISECONDS = 5
WORK_MILLISECONDS = 500

# Run before every document.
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
TOLD_NAMES = f"""(lists => lists.Characters.map((character, index) => [
    character.Symbol, ...{list(LANGUAGES)}.map(language => lists.Texts[lists.Names[language][index]] ?? null),
]))({TOLD_GAMES}.at(-1).lists)"""

# The same for the made-up archive. The human has no name in German.
EXPECTED_NAMES = [[PAL, *(NAMES[folder][0] for folder in ("en", "de", None))],
    [HUMAN, NAMES["en"][1], None, NAMES[None][1]]]
