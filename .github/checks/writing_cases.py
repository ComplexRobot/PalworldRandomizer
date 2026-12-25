# Usage: python -B .github/checks/writing_cases.py, after the tracked text files are listed. Runs writing.py on the
# clean tree and once for each case, as planted_cases.py runs them. The phrases come from the list in writing.py, so
# that this file holds none.
import writing
from file_kinds import CSHARP_FILE, JSON_FILE, MARKDOWN_FILE, TYPESCRIPT_FILE
from planted_cases import RUST_FILE, Case, append, clean_tree, python_command, run_cases
from report import at_line

# How a line break splits a phrase after its first word, by a file of the kind that is written so.
SPLITS = {
    MARKDOWN_FILE: "{0}\n{1}",
    CSHARP_FILE: "// {0}\n// {1}",
    TYPESCRIPT_FILE: "/**\n * {0}\n * {1}\n */",
    ".github/checks/format.sh": "# {0}\n# {1}",
    ".github/checks/report.py": '("{0} "\n    "{1}")',
    ".github/checks/text_files.py": '("{0} "\n    f"{1}")',
    RUST_FILE: "//! {0}\n//! {1}",
    "PalworldRandomizer.Core/Metadata/Languages.yml": "planted: >\n    {0}\n    {1}",
}


# A failing case that adds the text, in which each phrase starts on the line of its number, counted from 1, to the end
# of the file at each path. texts holds the text and the phrases by path.
def found(name, texts):
    plants, lines = [], []

    for path, (text, phrases) in texts.items():
        plant, numbers = append([path], f"\n{text}\n")
        above = numbers[path] - text.count("\n") - 1
        plants.append(plant)
        lines += [at_line(path, above + number, phrase) for number, phrase in phrases.items()]
    return Case(name, False, plants, lines)


# The case of the clean tree and those of the places in which the search finds a phrase or leaves a word.
def cases():
    several = [phrase for phrase in writing.PHRASES if " " in phrase]
    single = next(phrase for phrase in writing.PHRASES if " " not in phrase)
    first, rest = several[-1].split(" ", 1)
    split = {path: (text.format(first, rest), {text[:text.index("{0}")].count("\n") + 1: several[-1]})
        for path, text in SPLITS.items()}
    return [
        clean_tree(writing.PASSED),
        found("Each phrase in a document", {MARKDOWN_FILE: ("\n".join(writing.PHRASES),
            dict(enumerate(writing.PHRASES, 1)))}),
        found("A phrase in a string", {JSON_FILE: (f'"{several[0]}"', {1: several[0]})}),
        found("A phrase in capitals", {MARKDOWN_FILE: (several[0].upper(), {1: several[0].upper()})}),
        found("A phrase that a line break splits", split),
        Case("A word that starts like a phrase", True, [append([MARKDOWN_FILE], f"{single}thing\n")[0]],
            [writing.PASSED]),
    ]


if __name__ == "__main__":
    run_cases("writing", python_command(writing), cases())
