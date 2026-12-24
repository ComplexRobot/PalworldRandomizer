# Usage: python -B .github/checks/writing.py <check>, where the check is a name in CHECKS.
# Fails on each match of the check's phrases in the prose that prose.py reads: the comments in the tracked text files
# and the text of the Markdown documents, the HTML files and the .txt files. A phrase matches in any letter case and as
# whole words, with any white space between its words, so it matches when it is split across the lines of a comment. Run
# it with -B, so that importing prose.py writes no cache folder into the repo. Prints each match as "path:line: match"
# and exits 1 on any match or when prose.py fails. Exits 2 on an unknown check or a missing argument.
import re
import sys

import prose
import report

WHERE = "comments, Markdown documents, HTML files and .txt files"


# A finder of the phrases: a function that takes a text and yields a match for each phrase in it.
def phrases(*listed):
    words = [r"\s+".join(re.escape(word) for word in phrase.split()) for phrase in listed]
    return re.compile(rf"\b(?:{'|'.join(words)})\b", re.IGNORECASE).finditer


# Each check by its name: what its matches are, what to do with them and its finder.
CHECKS = {
    "connecting-phrases": (
        "connecting phrases",
        "Replace each with the one connecting word that means the same.",
        phrases("in order to", "due to the fact that"),
    ),
    "intensifiers": (
        "intensifiers",
        "Delete each, or replace the phrase with a word that says what is meant.",
        phrases("very", "really", "extremely"),
    ),
    "empty-phrases": (
        "empty phrases",
        "Rewrite each sentence with the thing that exists or acts as its subject.",
        phrases("there is", "there are", "the fact that"),
    ),
}


# Checks the prose for the phrases of the check that the argument names.
def main():
    if len(sys.argv) != 2 or sys.argv[1] not in CHECKS:
        report.print_error(
            f"Usage: python -B .github/checks/writing.py <check>, where the check is one of {', '.join(CHECKS)}")
        sys.exit(2)

    what, advice, find = CHECKS[sys.argv[1]]
    matches = [report.at_line(path, line + text.count("\n", 0, match.start()), " ".join(match.group().split()))
        for path, line, text in prose.texts() for match in find(text)]
    report.fail_on_any(matches, f"{what} in {WHERE}", advice)
    print(f"No {what} in {WHERE}.")


if __name__ == "__main__":
    main()
