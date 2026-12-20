# Usage: python -B .github/checks/abbreviations.py
# Fails on each declared name that writes an abbreviation against the names rule of CODING_STANDARDS.md. Judges the
# names that names.py reads as declared in C#, Python, JavaScript, TypeScript and shell, and the values of Name and
# x:Name in AXAML. Judges no string literal, no environment variable that a file assigns, no x:Key of AXAML and no name
# of HTML, CSS, YAML, MSBuild, the solution or the manifest. Run it with -B, so that importing names.py and prose.py
# writes no cache folder into the repo.
#
# The check strips the quotes from the ends of each name, such as those around a value of AXAML. The words of a name
# are its runs of letters, so underscores, hyphens and digits split it. A run of capitals in a word holds an
# abbreviation. When a lowercase letter follows the run, its last capital starts the next word and the rest is the
# abbreviation, so HTMLParser holds HTML and UIColor holds UI. A run that ends the word is an abbreviation whole, and so
# is a run that a lone s follows at the end of the word or before a capital, the plural of an abbreviation, as in IDs,
# unless the run is one capital that spells an abbreviation of TWO_LETTERS with the s.
# An abbreviation fails when it has more than MOST_LETTERS letters, and when it is ID or OK, which the rule writes Id
# and Ok.
#
# A word of two letters fails when it writes an abbreviation of TWO_LETTERS in word case, as Ui does in UiColor,
# because the rule keeps both capitals of such an abbreviation. The check cannot tell any other abbreviation
# of two letters written as a word from a word such as Is or On, so the list holds the abbreviations of two letters
# that names of the repo use and common ones, and no word. Written all lowercase, as at the start of the camelCase
# name uiColor, they pass. A lone capital and the s after it that spell an abbreviation of TWO_LETTERS, as Os does in
# MacOs and OsVersion and Js does in LoadJs, are that abbreviation written as a word and fail, while MacOS and IOs
# pass. A lone s after an I or an A that ends a run of three capitals reads as the word Is or As when a capital follows
# the s and the two capitals before it are an abbreviation of TWO_LETTERS, so UIIsReady holds UI and IOAsText holds
# IO, while APIsLoaded holds the plural of API.
#
# A name with a lowercase letter is judged in each of these languages. A name without one is judged only where its
# language writes that kind of name in camelCase or PascalCase: every name of C# and AXAML, a JavaScript or TypeScript
# name that is no constant of names.py, a TypeScript interface and a Python class. Such a name is one abbreviation of
# all its letters, so NPCID fails as a C# property. The other Python names, which are lowercase or, for constants, all
# capitals, the JavaScript and TypeScript constants, such as MAX_RELOADS, and the shell names may be all capitals.
#
# A prefix that a convention sets before a kind of name is no part of its words: the I of a C# or TypeScript interface
# and the T of a C# type parameter before a capital, and the PART_ that Avalonia sets before the name of a template
# part, which its control looks up by that name. A one-letter word before an abbreviation of two letters, as in
# ShowsAUIButton, reads as one abbreviation of three letters and fails.
#
# Prints the counts of names.py and the number of names judged. Exits 1 on any failure and when names.py fails.
import re

import names
import prose
import report

# A word of a name: a run of letters.
WORD = re.compile(prose.LETTER_RUN)

# A run of capitals in a word with the lowercase letters after it, and the lone s after a run that makes it plural.
CAPITALS = re.compile(r"([A-Z]+)([a-z]*)")
PLURAL = "s"

# The abbreviations of two letters that the rule writes as words, and the most letters that an abbreviation in
# capitals may have.
WRITTEN_AS_WORDS = {"ID", "OK"}
MOST_LETTERS = 2

# The abbreviations of two letters that fail when written as words, and the words that a lone s after a capital can
# make.
TWO_LETTERS = {"AI", "DB", "HP", "IO", "IP", "JS", "OS", "PC", "UI", "UX", "VM"}
WORDS_WITH_S = {"Is", "As"}

# The kinds of declaration whose names the check judges in each language, and those that each language writes in
# camelCase or PascalCase, where None stands for every kind. The kind of a Python name is the type of the node of the
# ast module that declares it, and the kind of an AXAML name is the attribute that holds it.
JUDGED = {
    names.CSHARP: None,
    names.PYTHON_LANGUAGE: None,
    names.JAVASCRIPT_LANGUAGE: None,
    names.TYPESCRIPT_LANGUAGE: None,
    names.SHELL_LANGUAGE: None,
    names.AXAML_LANGUAGE: names.AXAML_NAMES,
}
CAMEL_OR_PASCAL_CASE = {
    names.CSHARP: None,
    names.JAVASCRIPT_LANGUAGE: {names.NAME},
    names.TYPESCRIPT_LANGUAGE: {names.NAME, names.INTERFACE},
    names.AXAML_LANGUAGE: None,
    names.PYTHON_LANGUAGE: {"ClassDef"},
}

# The prefix before the words of a name, by its language and the kind of its declaration.
TEMPLATE_PART = re.compile(r"PART_")
INTERFACE_PREFIX = re.compile(r"I(?=[A-Z])")
PREFIXES = {
    (names.CSHARP, names.INTERFACE): INTERFACE_PREFIX,
    (names.TYPESCRIPT_LANGUAGE, names.INTERFACE): INTERFACE_PREFIX,
    (names.CSHARP, "type parameter"): re.compile(r"T(?=[A-Z])"),
    **{(names.AXAML_LANGUAGE, kind): TEMPLATE_PART for kind in names.AXAML_NAMES},
}


# Whether the table holds the kind of declaration for the language.
def listed(table, language, kind):
    return language in table and (table[language] is None or kind in table[language])


# The abbreviation of each run of capitals in the word, with the word in word case that its last capital starts. When
# lowercase letters follow the run, its last capital starts that word and the rest of the run is the abbreviation. A
# run that ends the word or is plural is an abbreviation whole, and no word follows it.
def abbreviations(word):
    for run in CAPITALS.finditer(word):
        capitals, lowercase = run.groups()
        if lowercase and not is_plural(capitals, lowercase, run.end() < len(word)):
            yield capitals[:-1], capitals[-1] + lowercase
        else:
            yield capitals, ""


# Whether a lone s makes the run plural. A run of one capital that spells an abbreviation of TWO_LETTERS with the s
# is no plural, as Os in MacOs. The s is the s of the word Is or As instead when a capital follows it and the capitals
# before the I or the A are an abbreviation of TWO_LETTERS.
def is_plural(capitals, lowercase, before_capital):
    word = capitals[-1] + lowercase
    spells_two_letters = len(capitals) == 1 and word.upper() in TWO_LETTERS
    is_word = before_capital and capitals[:-1] in TWO_LETTERS and word in WORDS_WITH_S
    return lowercase == PLURAL and not spells_two_letters and not is_word


# Whether the abbreviation breaks the rule.
def is_wrong(abbreviation):
    return len(abbreviation) > MOST_LETTERS or abbreviation in WRITTEN_AS_WORDS


# The abbreviations of the word that break the rule, and each abbreviation of TWO_LETTERS that it writes as a word.
def wrong_parts(word):
    for abbreviation, word_case in abbreviations(word):
        if is_wrong(abbreviation):
            yield abbreviation
        if word_case.upper() in TWO_LETTERS:
            yield word_case


# The abbreviations of the name that break the rule, judged by its language and the kind of its declaration.
def wrong_abbreviations(name, language, kind):
    prefix = PREFIXES.get((language, kind))
    match = prefix.match(name) if prefix else None
    rest = name[match.end():] if match else name
    words = WORD.findall(rest)
    if prose.has_lowercase(rest):
        return [part for word in words for part in wrong_parts(word)]
    letters = "".join(words)
    return [letters] if listed(CAMEL_OR_PASCAL_CASE, language, kind) and is_wrong(letters) else []


# The quotes around a value of AXAML.
QUOTES = "\"'"

judged = [declared for declared in names.declared() if listed(JUDGED, *declared[3:])]
if not judged:
    report.fail("No declared name of a judged language read")
wrong = []
for path, line, text, language, kind in judged:
    name = text.strip(QUOTES)
    found = wrong_abbreviations(name, language, kind)
    if found:
        wrong.append(report.at_line(path, line, f"{name} ({language} {kind}): {', '.join(found)}"))
report.fail_on_any(wrong, "declared names with an abbreviation that breaks the names rule",
    "Case each abbreviation as a word, as in HtmlTag, keep both capitals of one with two letters, as in UIColor, "
    "and write Id and Ok.")
print(f"{len(judged)} declared names judged, none with an abbreviation that breaks the names rule.")
