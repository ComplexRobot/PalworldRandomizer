# The pattern that finds an abbreviation that breaks the names rule of CODING_STANDARDS.md, for the checks in Python.
import re

from text_files import lines

PATTERNS = ".github/checks/Abbreviations.txt"


# The expressions of Abbreviations.txt as one pattern, which matches where one of them does. It judges a name without
# its prefix.
def read_pattern():
    return re.compile("|".join(line for line in lines(PATTERNS) if line and not line.startswith("#")))
