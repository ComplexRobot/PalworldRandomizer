# Usage: python -B .github/checks/abbreviations.py
# Fails on each declared name that writes an abbreviation against the names rule of CODING_STANDARDS.md. Reads the
# names that names.py reads, which are the names that the repo declares, and no string literal. Run it with -B, so that
# importing names.py and prose.py writes no cache folder into the repo.
#
# The words of a name are its runs of letters, so underscores, hyphens, digits and the quotes around a value of YAML
# or AXAML split it. A run of capitals in a word holds an abbreviation. When a lowercase letter follows the run, its
# last capital starts the next word and the rest is the abbreviation, so HTMLParser holds HTML and UIColor holds UI. A
# run that ends the word is an abbreviation whole, and so is a run that a lone s follows at the end of the word or
# before a capital, the plural of an abbreviation, as in IDs. An abbreviation fails when it has three or more letters,
# and when it is ID or OK, which the rule writes Id and Ok.
#
# A name with a lowercase letter is judged in every language. A name without one is judged only where its language
# writes that kind of name in camelCase or PascalCase, as one abbreviation of all its letters, so NPCID fails as a C#
# property. Everywhere else a name may be all capitals: the Python names other than classes, which are lowercase or,
# for constants, all capitals, shell variables, CSS classes and HTML ids, which are lowercase with hyphens, and the
# names that a workflow declares, among them its environment variables.
#
# A prefix that a convention sets before a kind of name is no part of its words: the I of a C# interface and the T of
# a C# type parameter before a capital, and the PART_ that Avalonia sets before the name of a template part, which
# its control looks up by that name. A one-letter word before an abbreviation of two letters, as in ShowsAUIButton,
# reads as one abbreviation of three letters and fails.
#
# Prints the counts of names.py and the number of names judged. Exits 1 on any failure and when names.py fails.
import re
import sys

import names
import prose

# A word of a name: a run of letters.
WORD = re.compile(r"[^\W\d_]+")

# A run of capitals in a word, and the lone s after a run that makes it plural.
CAPITALS = re.compile(r"[A-Z]+")
PLURAL = re.compile(r"s(?![a-z])")

# The abbreviations of two letters that the rule writes as words.
WRITTEN_AS_WORDS = {"ID", "OK"}

# The kinds of name that each language of names.py writes in camelCase or PascalCase, where None stands for every
# kind. The C# kinds are those of the csharp-rules tool. The repo's JavaScript writes its const bindings in camelCase.
CAMEL_OR_PASCAL_CASE = {names.CSHARP: None, "JavaScript": None, "AXAML": None, "Python": {"class"}}

# The prefix before the words of a name, by its language and its kind.
PREFIXES = {
    (names.CSHARP, "interface"): re.compile(r"I(?=[A-Z])"),
    (names.CSHARP, "type parameter"): re.compile(r"T(?=[A-Z])"),
    ("AXAML", names.NAME): re.compile(r"PART_"),
}


# The abbreviation of each run of capitals in the word: the run without its last capital when a lowercase letter
# follows, and else the whole run.
def abbreviations(word):
    for run in CAPITALS.finditer(word):
        whole = run.end() == len(word) or PLURAL.match(word, run.end())
        yield run.group() if whole else run.group()[:-1]


# Whether the abbreviation breaks the rule.
def is_wrong(abbreviation):
    return len(abbreviation) > 2 or abbreviation in WRITTEN_AS_WORDS


# The abbreviations of the name that break the rule, judged by its language and its kind.
def wrong_abbreviations(name, language, kind):
    prefix = PREFIXES.get((language, kind))
    match = prefix.match(name) if prefix else None
    rest = name[match.end():] if match else name
    words = WORD.findall(rest)
    if any(character.islower() for character in rest):
        return [abbreviation for word in words for abbreviation in abbreviations(word) if is_wrong(abbreviation)]
    kinds = CAMEL_OR_PASCAL_CASE.get(language, set())
    letters = "".join(words)
    return [letters] if (kinds is None or kind in kinds) and is_wrong(letters) else []


declared = names.declared()
if not declared:
    prose.fail("No declared name read")
wrong = []
for path, line, text, language, kind in declared:
    name = text.strip("\"'")
    found = wrong_abbreviations(name, language, kind)
    if found:
        wrong.append(f"{path}:{line}: {name} ({language} {kind}): {', '.join(found)}")
if wrong:
    print(f"::error::{len(wrong)} declared names with an abbreviation that breaks the names rule")
    print("\n".join(wrong))
    print("Case each abbreviation as a word, as in HtmlTag, keep both capitals of one with two letters, as in UIColor, "
        "and write Id and Ok.")
    sys.exit(1)
print(f"{len(declared)} declared names judged, none with an abbreviation that breaks the names rule.")
