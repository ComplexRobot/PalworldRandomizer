# Usage: python -B .github/checks/writing.py <check>, where the check is a name in CHECKS.
# Fails on each match of the check's patterns in the prose that prose.py reads: the comments in the tracked text files
# and the text of the Markdown documents, the HTML files and the .txt files. The check american-spelling also reads the
# declared names, the string literals and the regex patterns that names.py reads. A pattern matches in any letter case
# and as whole words, with any white space between the words of a phrase, so a phrase matches when it is split across
# the lines of a comment. Run it with -B, so that importing prose.py and names.py writes no cache folder into the repo.
# Prints each match as "path:line: match" and exits 1 on any match or when prose.py or names.py fails. Exits 2 on an
# unknown check or a missing argument.
import collections
import itertools
import re
import sys

import names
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

# A name of a text: letters, digits, underscores and hyphens, with an ending after an apostrophe such as the "'s" of
# VarCon's possessives. Underscores, hyphens and digits separate the words of a name. In a name that holds a lowercase
# letter, each capital letter also starts a word, so "UIColour" holds the words "U", "I" and "Colour". The words of a
# name without a lowercase letter, such as "UI_COLOUR", are its runs of letters. An ending belongs to the word before
# it.
NAME = re.compile(r"[\w-]+(?:'[A-Za-z]+)?")
LOWERCASE = r"[^\W\dA-Z_]"
ENDING = r"(?:'[A-Za-z]+)?"
MIXED_CASE_WORD = re.compile(rf"(?:[A-Z]|{LOWERCASE}){LOWERCASE}*{ENDING}")
SINGLE_CASE_WORD = re.compile(rf"[^\W\d_]+{ENDING}")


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
# does not, matched in any letter case against each word of each name. Capitalized spellings of VarCon are proper
# names, such as Goes, and are left out. A word with an ending is British when it is British with its ending or
# without it.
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
    return lambda text: (word for word in words(text) if is_british(word.group().lower(), british))


# Whether the lowercase word is among the British spellings with its ending or without it. VarCon tags some
# possessives British, such as "mum's", whose word without the ending it also tags American, and it lists most words
# only without an ending, such as "initialiser".
def is_british(word, british):
    return word in british or word.split("'", 1)[0] in british


# The words of the names of the text, as matches.
def words(text):
    for name in NAME.finditer(text):
        word = MIXED_CASE_WORD if any(character.islower() for character in name.group()) else SINGLE_CASE_WORD
        yield from word.finditer(text, name.start(), name.end())


# What prose.py reads, and what names.py reads for the check american-spelling, as the message of a check names them.
PROSE_READ = ["comments", "Markdown documents", "HTML files", ".txt files"]
NAMES_READ = ["declared names", "string literals", "regex patterns"]


# The items as a list in a sentence.
def listed(items):
    return f"{', '.join(items[:-1])} and {items[-1]}"


# The texts that a check reads, with what they are: the prose of prose.py, or the prose and the names, string literals
# and regex patterns of names.py.
PROSE = (listed(PROSE_READ), (prose.texts,))
PROSE_AND_NAMES = (listed(PROSE_READ + NAMES_READ), (prose.texts, names.texts))


# Each check by its name: what its matches are, what to do with them, the function that builds its finder and the
# texts it reads.
CHECKS = {
    "connecting-phrases": (
        "connecting phrases",
        "Replace each with the one connecting word that means the same.",
        lambda: phrases("in order to", "due to the fact that"),
        PROSE,
    ),
    "intensifiers": (
        "intensifiers",
        "Delete each, or replace the phrase with a word that says what is meant.",
        lambda: phrases("very", "really", "extremely"),
        PROSE,
    ),
    "american-spelling": (
        "British spellings",
        "Replace each with the American spelling.",
        british_spellings,
        PROSE_AND_NAMES,
    ),
    "empty-phrases": (
        "empty phrases",
        "Rewrite each sentence with the thing that exists or acts as its subject.",
        lambda: phrases("there is", "there are", "the fact that"),
        PROSE,
    ),
}

if len(sys.argv) != 2 or sys.argv[1] not in CHECKS:
    print(f"::error::Usage: python -B .github/checks/writing.py <check>, where the check is one of {', '.join(CHECKS)}")
    sys.exit(2)
what, advice, finder, (where, readers) = CHECKS[sys.argv[1]]
find = finder()
matches = []
for path, line, text in itertools.chain.from_iterable(read() for read in readers):
    for match in find(text):
        number = line + text.count("\n", 0, match.start())
        matches.append(f"{path}:{number}: {' '.join(match.group().split())}")
if matches:
    print(f"::error::{len(matches)} {what} in {where}")
    print("\n".join(matches))
    print(advice)
    sys.exit(1)
print(f"No {what} in {where}.")
