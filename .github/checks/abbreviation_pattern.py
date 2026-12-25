# The pattern that finds an abbreviation that breaks the names rule of CODING_STANDARDS.md, and what a report says of
# it, for the checks in Python.
import re

from text_files import lines

PATTERNS = ".github/checks/Abbreviations.txt"

# What a report says of a name with such an abbreviation, and how to write one.
WRONG_CASE = "holds an abbreviation in the wrong case"
ADVICE = ("Case an abbreviation as a word, as in HtmlTag, keep both capitals of one with two letters, as in UIColor, "
    "and write Id and Ok.")


# The expressions of Abbreviations.txt as one pattern, which matches where one of them does. It judges a name without
# its prefix.
def read_pattern():
    return re.compile("|".join(line for line in lines(PATTERNS) if line and not line.startswith("#")))
