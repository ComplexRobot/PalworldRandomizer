# Usage: python -B .github/checks/writing.py, after the tracked text files are listed.
# Fails on each of PHRASES in the files of files.txt, the tracked files .gitattributes declares text. Reads their whole
# text, so that a phrase counts in a comment, a document, a string of the code and a text of the app alike. A phrase
# matches in any letter case and as whole words. It matches also when a line break splits it, with the signs between its
# words that start a line of a comment, join two strings, start the second one or escape the break. Leaves out the
# license of the app, which others wrote, and this file, which holds the list. Prints each match as "path:line: match"
# and exits 1 on any.
import re

from file_kinds import LICENSE
from report import at_line, fail_on_any
from text_files import read, text_files

PHRASES = (
    # Connecting phrases, which one word replaces.
    "in order to",
    "due to the fact that",
    # Intensifiers.
    "very",
    "really",
    "extremely",
    # Phrases that keep the thing that exists or acts from being the subject.
    "there is",
    "there are",
    "the fact that",
)
LEFT_OUT = (LICENSE, ".github/checks/writing.py")

# What may stand between two words of a phrase. An f counts only before the quote of its string, and a $ too.
BETWEEN = r"""(?:[\s#/*"'+!`\\]|\bf(?=["'])|\$(?="))+"""
PATTERN = re.compile(rf"\b(?:{'|'.join(BETWEEN.join(phrase.split()) for phrase in PHRASES)})\b", re.IGNORECASE)
PASSED = "No text file holds one of the phrases of writing.py."


# The reports of the phrases in the file at the path.
def phrases_in(path):
    text = read(path)
    return [at_line(path, text.count("\n", 0, match.start()) + 1, re.sub(BETWEEN, " ", match.group()))
        for match in PATTERN.finditer(text)]


# Checks the text files, and exits with 1 when one holds a phrase.
def main():
    files = [path for path in text_files() if path not in LEFT_OUT]
    print(f"{len(files)} text files searched.")
    fail_on_any([report for path in files for report in phrases_in(path)], "empty phrases in text files",
        "Write the one connecting word that means the same, leave an intensifier out, and make the thing that exists "
        "or acts the subject.")
    print(PASSED)


if __name__ == "__main__":
    main()
