# Usage: python -B .github/checks/spelling_cases.py, in the job of the spelling after the tracked text files are listed
# and with typos from PyPI on the PYTHONPATH. Runs spelling.sh on the clean tree and once for each case, as
# planted_cases.py runs them. Each word that typos must find is written in two parts, so that this file holds none.
from file_kinds import NPM_LOCKFILE, RENDERER
from planted_cases import Case, append, replace, run_cases

CHECK = ["bash", ".github/checks/spelling.sh"]
CSHARP_FILE = ".github/checks/csharp-rules/BlankLines.cs"
TYPESCRIPT_FILE = f"{RENDERER}/Lint/TypedRules.ts"
JSON_FILE = "global.json"
MARKDOWN = "AGENTS.md"
LOCKFILE_VERSION = '"lockfileVersion": 3,'

BRITISH = "colo" + "ur"
AMERICAN = "color"
# A word that only the settings hold.
ADDED = "random" + "iser"
MISSPELLED = "reci" + "eve"


# The report of the word at the column of the line of the file at the path.
def report(path, line, column, word, right):
    return f"{path}:{line}:{column}: error: `{word}` should be `{right}`"


# A failing case that adds the line, in which the word stands once, to the end of the file at the path.
def found(where, path, line, word, right):
    plant, numbers = append([path], f"\n{line}\n")
    return Case(f"{word} in {where}", False, [plant],
        [report(path, numbers[path], line.index(word) + 1, word, right)])


# The case of the clean tree and those of the places in which typos finds a word or leaves it.
def cases():
    return [
        Case("Clean tree", True, [], []),
        Case(f"{BRITISH} in the npm lock file", True,
            [replace(NPM_LOCKFILE, LOCKFILE_VERSION, f'{LOCKFILE_VERSION}\n    "{BRITISH}": true,')], []),
        found("a document", MARKDOWN, f"The {BRITISH} of a tab.", BRITISH, AMERICAN),
        found("a document", MARKDOWN, f"The {MISSPELLED} button.", MISSPELLED, "receive"),
        found("a comment", TYPESCRIPT_FILE, f"/** The {ADDED}. */", ADDED, "randomizer"),
        found("a string", JSON_FILE, f'"{BRITISH}"', BRITISH, AMERICAN),
        found("a name of C#", CSHARP_FILE, f"class UI{BRITISH.capitalize()} {{ }}", BRITISH.capitalize(),
            AMERICAN.capitalize()),
        found("a constant", TYPESCRIPT_FILE, f"const {BRITISH.upper()}_COUNT = 1;", BRITISH.upper(), AMERICAN.upper()),
    ]


if __name__ == "__main__":
    run_cases("spelling", CHECK, cases())
