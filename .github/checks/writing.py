# Usage: python -B .github/checks/writing.py <check>, where the check is a name in CHECKS.
# Fails on each match of the check's patterns in the prose that prose.py reads: the comments in the tracked text files
# and the text of the Markdown documents. A pattern matches in any letter case and as whole words, with any white
# space between the words of a phrase, so a phrase matches when it is split across the lines of a comment. Run it with
# -B, so that importing prose.py writes no cache folder into the repo. Prints each match as "path:line: match" and
# exits 1 on any match or when prose.py fails. Exits 2 on an unknown check or a missing argument.
import collections
import re
import sys

import prose

# The VarCon file of the submodule wordlist, which holds four Latin-1 characters that are not UTF-8. The check
# american-spelling reads its patterns from this file and fails when the submodule is not checked out.
WORDLIST = ".github/checks/wordlist"
VARCON = f"{WORDLIST}/varcon/varcon.txt"
VARCON_ENCODING = "latin-1"

# The spelling categories of VarCon for American English and for British English with "ise" and with "ize".
AMERICAN = "A"
BRITISH = {"B", "Z"}

# The marks after a category in a VarCon tag under which the variety uses the spelling: none, "." for equal and "v"
# for variant. The marks "V", "-" and "x" name a spelling that the variety seldom or never uses.
USED_MARKS = {"", ".", "v"}

# A word of the prose, with an ending after an apostrophe such as the "'s" of VarCon's possessives.
WORD = re.compile(r"\b[a-z]+(?:'[a-z]+)?\b", re.IGNORECASE)


# A finder of the phrases: a function that takes a text and yields a match for each phrase in it.
def phrases(*listed):
    words = [r"\s+".join(re.escape(word) for word in phrase.split()) for phrase in listed]
    return re.compile(rf"\b(?:{'|'.join(words)})\b", re.IGNORECASE).finditer


# Each spelling on a line of VarCon with the categories among AMERICAN and BRITISH whose tags use it. A line holds
# spellings separated by " / ", each after its tags and ": ", then usage notes after " | ", and a "#" starts a comment.
# A tag is a category and a mark. A number among the tags is a column number and names no category.
def tagged_spellings(line):
    entries = line.split("#", 1)[0].split(" | ", 1)[0].strip()
    for entry in entries.split(" / ") if entries else []:
        tags, spelling = entry.split(": ")
        yield spelling, {tag[0] for tag in tags.split() if tag[0] in {AMERICAN, *BRITISH} and tag[1:] in USED_MARKS}


# A finder of the British spellings: the lowercase spellings of VarCon that British English uses and American English
# does not, matched in any letter case. Capitalized spellings of VarCon are proper names, such as Goes, and are left
# out.
def british_spellings():
    categories = collections.defaultdict(set)
    try:
        file = open(VARCON, encoding=VARCON_ENCODING)
    except FileNotFoundError:
        prose.fail(f"{VARCON} is missing. The checkout step of the job must check out the submodule {WORDLIST}.")
    with file:
        for line in file:
            for spelling, used_by in tagged_spellings(line):
                categories[spelling] |= used_by
    british = {spelling for spelling, used_by in categories.items()
        if spelling.islower() and used_by & BRITISH and AMERICAN not in used_by}
    return lambda text: (match for match in WORD.finditer(text) if match.group().lower() in british)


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
    "american-spelling": (
        "British spellings",
        "Replace each with the American spelling.",
        british_spellings,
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
