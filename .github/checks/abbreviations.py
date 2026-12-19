# Usage: python -B .github/checks/abbreviations.py
# Fails on each declared name that writes an abbreviation against the names rule of CODING_STANDARDS.md. Judges the
# names that names.py reads as declared in C#, Python, JavaScript and shell, and the values of Name and x:Name in
# AXAML. Judges no string literal, no environment variable that a file assigns, no x:Key of AXAML and no name of HTML,
# CSS, YAML, MSBuild, the solution or the manifest. Run it with -B, so that importing names.py and prose.py writes no
# cache folder into the repo.
#
# The words of a name are its runs of letters, so underscores, hyphens, digits and the quotes around a value of AXAML
# split it. A run of capitals in a word holds an abbreviation. When a lowercase letter follows the run, its last
# capital starts the next word and the rest is the abbreviation, so HTMLParser holds HTML and UIColor holds UI. A run
# that ends the word is an abbreviation whole, and so is a run that a lone s follows at the end of the word or before
# a capital, the plural of an abbreviation, as in IDs. An abbreviation fails when it has three or more letters, and
# when it is ID or OK, which the rule writes Id and Ok.
#
# A name with a lowercase letter is judged in each of these languages. A name without one is judged only where its
# language writes that kind of name in camelCase or PascalCase: every name of C#, JavaScript and AXAML and a Python
# class. Such a name is one abbreviation of all its letters, so NPCID fails as a C# property. The other Python names,
# which are lowercase or, for constants, all capitals, and the shell names may be all capitals.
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

# The languages of names.py that the tables below name more than once.
AXAML = "AXAML"
JAVASCRIPT = "JavaScript"
PYTHON = "Python"

# A word of a name: a run of letters.
WORD = re.compile(r"[^\W\d_]+")

# A run of capitals in a word, and the lone s after a run that makes it plural.
CAPITALS = re.compile(r"[A-Z]+")
PLURAL = re.compile(r"s(?![a-z])")

# The abbreviations of two letters that the rule writes as words.
WRITTEN_AS_WORDS = {"ID", "OK"}

# The kinds of declaration whose names the check judges in each language, and those that each language writes in
# camelCase or PascalCase, where None stands for every kind. The kind of a Python name is the type of the node of the
# ast module that declares it, and the kind of an AXAML name is the attribute that holds it.
JUDGED = {names.CSHARP: None, PYTHON: None, JAVASCRIPT: None, "shell": None, AXAML: {"Name", "x:Name"}}
CAMEL_OR_PASCAL_CASE = {names.CSHARP: None, JAVASCRIPT: None, AXAML: None, PYTHON: {"ClassDef"}}

# The prefix before the words of a name, by its language and the kind of its declaration.
TEMPLATE_PART = re.compile(r"PART_")
PREFIXES = {
    (names.CSHARP, "interface"): re.compile(r"I(?=[A-Z])"),
    (names.CSHARP, "type parameter"): re.compile(r"T(?=[A-Z])"),
    (AXAML, "Name"): TEMPLATE_PART,
    (AXAML, "x:Name"): TEMPLATE_PART,
}


# Whether the table holds the kind of declaration for the language.
def listed(table, language, kind):
    return language in table and (table[language] is None or kind in table[language])


# The abbreviation of each run of capitals in the word: the run without its last capital when a lowercase letter
# follows, and else the whole run.
def abbreviations(word):
    for run in CAPITALS.finditer(word):
        whole = run.end() == len(word) or PLURAL.match(word, run.end())
        yield run.group() if whole else run.group()[:-1]


# Whether the abbreviation breaks the rule.
def is_wrong(abbreviation):
    return len(abbreviation) > 2 or abbreviation in WRITTEN_AS_WORDS


# The abbreviations of the name that break the rule, judged by its language and the kind of its declaration.
def wrong_abbreviations(name, language, kind):
    prefix = PREFIXES.get((language, kind))
    match = prefix.match(name) if prefix else None
    rest = name[match.end():] if match else name
    words = WORD.findall(rest)
    if any(character.islower() for character in rest):
        return [abbreviation for word in words for abbreviation in abbreviations(word) if is_wrong(abbreviation)]
    letters = "".join(words)
    return [letters] if listed(CAMEL_OR_PASCAL_CASE, language, kind) and is_wrong(letters) else []


judged = [declared for declared in names.declared() if listed(JUDGED, *declared[3:])]
if not judged:
    prose.fail("No declared name of a judged language read")
wrong = []
for path, line, text, language, kind in judged:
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
print(f"{len(judged)} declared names judged, none with an abbreviation that breaks the names rule.")
