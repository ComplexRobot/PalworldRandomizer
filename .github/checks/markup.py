# The markup rule of CODING_STANDARDS.md in every .axaml file of files.txt (the tracked files
# .gitattributes declares text). Reads each file as markup, so text inside a comment or an
# attribute value never counts as a tag. Reports each start tag, end tag or comment that does not
# begin its own line four spaces deeper per enclosing element, a start tag that is not on one
# line although it fits within 120 characters or not one attribute per line one step deeper
# although it does not, a comment that is not directly above an element or another comment or
# not in the one-line or the block form, a file that does not open with a comment, an element
# that holds other elements without an empty line above it and its comments (the root and the
# first element in its parent excepted), a Name, x:Name, x:Key or namespace prefix of a single
# letter (x for the XAML namespace excepted), an element with no content that does not close
# itself, and markup the check cannot read. Fails when files.txt names no .axaml file. Prints
# the number of files checked and each problem with its file and line.
import os
import re
import sys

LIMIT = 120
STEP = 4
XAML_NAMESPACE = "http://schemas.microsoft.com/winfx/2006/xaml"
NAMED = {"Name", "x:Name", "x:Key"}
NAME = r"[A-Za-z_][^\s<>/=\"']*"
VALUE = r"\"[^\"]*\"|'[^']*'"
ATTRIBUTE = re.compile(rf"({NAME})\s*=\s*({VALUE})")
TOKEN = re.compile(
    r"(?P<comment><!--(?P<words>.*?)-->)"
    rf"|</(?P<end>{NAME})\s*>"
    rf"|<(?P<start>{NAME})(?P<attributes>(?:\s+{NAME}\s*=\s*(?:{VALUE}))*)\s*(?P<closed>/?)>"
    r"|(?P<text>[^<]+)",
    re.S)


# The tokens of the text in order, and the offset where no token matches, or None.
def tokens_of(text):
    found = []
    position = 0
    while position < len(text):
        token = TOKEN.match(text, position)
        if not token:
            return found, position
        found.append(token)
        position = token.end()
    return found, None


# True when the token is text of white space only.
def blank(token):
    return token["text"] is not None and not token["text"].strip()


# True when the token is white space that holds exactly one line break.
def line_break(token):
    return blank(token) and token["text"].count("\n") == 1


# The attribute matches of a start tag, each with its position in the text.
def attributes_of(token):
    return list(ATTRIBUTE.finditer(token.string, token.start("attributes"), token.end("attributes")))


# The start tag laid out as the rule says at the column: on one line when it fits within the
# limit, else its name alone and one attribute per line one step deeper.
def layout(token, column):
    attributes = [f"{attribute[1]}={attribute[2]}" for attribute in attributes_of(token)]
    ending = " />" if token["closed"] else ">"
    one_line = " ".join([f"<{token['start']}", *attributes]) + ending
    if column + len(one_line) <= LIMIT:
        return one_line
    indent = "\n" + " " * (column + STEP)
    return f"<{token['start']}" + "".join(indent + attribute for attribute in attributes) + ending


# True when the attribute is a Name, x:Name or x:Key of one letter, or declares a namespace prefix
# of one letter other than x for the XAML namespace.
def single_letter(attribute):
    name = attribute[1]
    value = attribute[2][1:-1]
    if name in NAMED:
        return len(value) == 1
    return name.startswith("xmlns:") and len(name) == len("xmlns:") + 1 and (name, value) != (
        "xmlns:x", XAML_NAMESPACE)


# What is wrong with the form of the comment at the column, or None.
def comment_form(token, column):
    words = token["words"]
    if "\n" not in words:
        return None if words.strip() and words == f" {words.strip()} " else "one-line comment not as <!-- text -->"
    rows = words.split("\n")
    body = rows[1:-1]
    if rows[0] or rows[-1] != " " * column or not body or any(
            not row.strip() or row != " " * (column + STEP) + row.strip() for row in body):
        return "block comment without <!-- and --> on lines of their own and its text one step deeper"
    if column + len(f"<!-- {' '.join(row.strip() for row in body)} -->") <= LIMIT:
        return "block comment that fits on one line"
    return None


# The depth of each tag and comment by token index, the start tags of elements that hold an
# element, that hold anything and that are first in their parent, or the offset and problem
# where the tags do not nest.
def nesting(tokens):
    depths = {}
    holding = set()
    filled = set()
    first = set()
    open_elements = []
    for index, token in enumerate(tokens):
        if open_elements and token["end"] is None and not blank(token):
            filled.add(open_elements[-1])
        if token["start"]:
            depths[index] = len(open_elements)
            if open_elements and open_elements[-1] not in holding:
                first.add(index)
            if open_elements:
                holding.add(open_elements[-1])
            if not token["closed"]:
                open_elements.append(index)
        elif token["end"]:
            if not open_elements or tokens[open_elements[-1]]["start"] != token["end"]:
                return None, (token.start(), "end tag that closes no open element")
            depths[index] = len(open_elements) - 1
            open_elements.pop()
        elif token["comment"] is not None:
            depths[index] = len(open_elements)
    if open_elements:
        return None, (tokens[open_elements[-1]].start(), "start tag that is never closed")
    return (depths, holding, filled, first), None


# The line of the first comment of the run of comments directly above the token at the index.
def top_line(text, tokens, index):
    top = index
    while top >= 2 and tokens[top - 2]["comment"] is not None and line_break(tokens[top - 1]):
        top -= 2
    return text.count("\n", 0, tokens[top].start())


# The problems of one file, each as path:line: problem: line.
def judge(path, text):
    lines = text.split("\n")
    problems = []

    def report(offset, problem):
        number = text.count("\n", 0, offset) + 1
        problems.append(f"{path}:{number}: {problem}: {lines[number - 1]!r}")

    tokens, unreadable = tokens_of(text)
    if unreadable is not None:
        report(unreadable, "markup the check cannot read")
        return problems
    structure, broken = nesting(tokens)
    if broken:
        report(*broken)
        return problems
    depths, holding, filled, first = structure
    if not tokens or tokens[0]["comment"] is None:
        report(0, "file that does not open with a comment")
    for index, token in enumerate(tokens):
        if token["text"] is not None:
            continue
        start = token.start()
        column = start - (text.rfind("\n", 0, start) + 1)
        if text[start - column:start].strip():
            report(start, "tag or comment that does not begin its own line")
        elif column != depths[index] * STEP:
            report(start, f"indented {column} spaces where its depth needs {depths[index] * STEP}")
        if token["comment"] is not None:
            form = comment_form(token, column)
            if form:
                report(start, form)
            following = tokens[index + 1:index + 3]
            if len(following) < 2 or not line_break(following[0]) or (
                    not following[1]["start"] and following[1]["comment"] is None):
                report(start, "comment not directly above an element or another comment")
        if not token["start"]:
            continue
        if token.group() != layout(token, column):
            report(start, "start tag not on one line within 120 characters or else one attribute per line")
        for attribute in attributes_of(token):
            if single_letter(attribute):
                report(attribute.start(), f"single-letter name {attribute.group()}")
        if not token["closed"] and index not in filled:
            report(start, "element with no content that does not close itself")
        if index in holding and depths[index] > 0 and index not in first:
            above = lines[top_line(text, tokens, index) - 1]
            if above.strip():
                report(start, "element that holds other elements without an empty line before it")
    return problems


with open(os.path.join(os.environ["RUNNER_TEMP"], "files.txt"), encoding="utf-8") as list_file:
    files = [line.strip() for line in list_file]
files = [path for path in files if path.lower().endswith(".axaml")]
problems = []
for path in files:
    with open(path, encoding="utf-8") as file:
        problems.extend(judge(path, file.read()))
print(f"{len(files)} .axaml files checked.")
if not files:
    print("::error::files.txt names no .axaml file, so the markup check judged nothing")
    sys.exit(1)
if problems:
    print(f"::error::{len(problems)} markup problems")
    print("\n".join(problems))
    sys.exit(1)
print("Every .axaml file follows the markup rule of the coding standards.")
