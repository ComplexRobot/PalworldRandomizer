# Usage: python -B .github/checks/writing.py <check>, where the check is connecting-phrases, intensifiers or
# empty-phrases.
# Fails on each match of the check's patterns in the prose that prose.py reads: the comments in the tracked text files
# and the text of the Markdown documents. A pattern matches in any letter case and as whole words, with any white
# space between the words of a phrase, so a phrase matches when it is split across the lines of a comment. Run it with
# -B, so that importing prose.py writes no cache folder into the repo. Prints each match as "path:line: match" and
# exits 1 on any match or when prose.py fails. Exits 2 on an unknown check or a missing argument.
import re
import sys

import prose


# A finder of the phrases: a function that takes a text and yields a match for each phrase in it.
def phrases(*listed):
    words = [r"\s+".join(re.escape(word) for word in phrase.split()) for phrase in listed]
    return re.compile(rf"\b(?:{'|'.join(words)})\b", re.IGNORECASE).finditer


# Each check by its name: what its matches are, what to do with them and the function that builds its finder.
CHECKS = {
    "connecting-phrases": (
        "connecting phrases",
        "Replace each with the one connecting word that means the same.",
        lambda: phrases("in order to", "due to the fact that"),
    ),
    "intensifiers": (
        "intensifiers",
        "Delete each, or replace the phrase with a word that says what is meant.",
        lambda: phrases("very", "really", "extremely"),
    ),
    "empty-phrases": (
        "empty phrases",
        "Rewrite each sentence with the thing that exists or acts as its subject.",
        lambda: phrases("there is", "there are", "the fact that"),
    ),
}

if len(sys.argv) != 2 or sys.argv[1] not in CHECKS:
    print(f"::error::Usage: python -B .github/checks/writing.py <check>, where the check is one of {', '.join(CHECKS)}")
    sys.exit(2)
what, advice, finder = CHECKS[sys.argv[1]]
find = finder()
matches = []
for path, line, text in prose.texts():
    for match in find(text):
        number = line + text.count("\n", 0, match.start())
        matches.append(f"{path}:{number}: {' '.join(match.group().split())}")
if matches:
    print(f"::error::{len(matches)} {what} in comments and Markdown documents")
    print("\n".join(matches))
    print(advice)
    sys.exit(1)
print(f"No {what} in comments and Markdown documents.")
