# Usage: python -B .github/checks/python_rules.py, with ruff from PyPI on the PYTHONPATH.
# Fails on each place in a Python file of files.txt, the tracked files .gitattributes declares text, that breaks a rule
# of CODING_STANDARDS.md. The ast module of Python finds the statements that open a block without an empty line above
# them, the classes and functions without a comment above them, the functions that are too long, the global statements
# and the abbreviations in the wrong case in the names of classes. Ruff finds the breaks of RUFF_RULES and of
# NESTING_RULE. Fails also when files.txt lists no Python file and when a file has a syntax error.
import ast
import json
import os
import subprocess
import sys

from abbreviation_pattern import ADVICE, WRONG_CASE, read_pattern
from file_kinds import PYTHON
from function_limits import MOST_LEVELS, MOST_LINES, TOO_LONG
from report import at_line, exit_if_any, fail, report_any
from text_files import files_of, lines

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)

# The statements that open a block, with the words that name them.
OPENING = {
    ast.If: "if",
    ast.For: "for",
    ast.AsyncFor: "async for",
    ast.While: "while",
    ast.Try: "try",
    ast.TryStar: "try",
    ast.With: "with",
    ast.AsyncWith: "async with",
    ast.Match: "match",
}

# The rules of Ruff: unused imports and variables, an except without a type, an except that catches every error and one
# that only passes, and the casing of the names of classes, functions, arguments and variables.
RUFF_RULES = ("F401", "F841", "E722", "BLE001", "S110", "N801", "N802", "N803", "N806", "N815", "N816")
# The rule of Ruff for the nesting of blocks in a function, and its settings. It runs apart from RUFF_RULES, because it
# needs --preview, which changes what F401 finds.
NESTING_RULE = "PLR1702"
NESTING_SETTINGS = ("--preview", "--config", f"lint.pylint.max-nested-blocks={MOST_LEVELS}")
# The newest syntax that the Pythons of the jobs read.
RUFF_TARGET = "py314"
# The exit code of Ruff when it found breaks, which is 0 when it found none and another one when it could not run.
RUFF_FOUND = 1

PASSED = "No Python file breaks a rule of python_rules.py."


# The lists of statements in the tree: the body of the module and each block.
def blocks(tree):
    for node in ast.walk(tree):
        for field in ("body", "orelse", "finalbody"):
            block = getattr(node, field, None)

            if isinstance(block, list):
                yield block


# Whether the line of the text, counted from 1, holds only a comment.
def is_comment(text, number):
    return number > 0 and text[number - 1].lstrip().startswith("#")


# Each statement that opens a block and has no empty line above it or above the comment on the lines directly above it,
# unless it is the first of its block.
def missing_empty_lines(tree, text):
    for block in blocks(tree):
        for statement in block[1:]:
            above = statement.lineno - 1

            while is_comment(text, above):
                above -= 1

            if type(statement) in OPENING and text[above - 1].strip():
                yield statement.lineno, OPENING[type(statement)]


# Each class and function that has no comment on the line above it or above its decorators.
def missing_comments(tree, text):
    for node in ast.walk(tree):
        if isinstance(node, (ast.ClassDef, *FUNCTIONS)):
            first = min(part.lineno for part in (node, *node.decorator_list))

            if not is_comment(text, first - 1):
                yield node.lineno, node.name


# Each function that has too many lines from its def, which stands below its decorators, to its last line.
def long_functions(tree):
    for node in ast.walk(tree):
        if isinstance(node, FUNCTIONS):
            length = node.end_lineno - node.lineno + 1

            if length > MOST_LINES:
                yield node.lineno, f"{node.name} is {length} lines"


# Each global statement. PLW0603 of Ruff misses one whose names only an unpacking, a for or a with sets.
def global_statements(tree):
    return ((node.lineno, f"global {', '.join(node.names)}") for node in ast.walk(tree) if isinstance(node, ast.Global))


# Each class whose name holds an abbreviation that the pattern finds.
def wrong_abbreviations(tree, pattern):
    return ((node.lineno, node.name) for node in ast.walk(tree)
        if isinstance(node, ast.ClassDef) and pattern.search(node.name))


# The tree of the text of the file at the path. Fails on a syntax error.
def parsed(path, text):
    try:
        return ast.parse("\n".join(text), path)
    except SyntaxError as error:
        fail(at_line(path, error.lineno, f"Python finds a syntax error: {error.msg}"))


# What Ruff reports for the files at the paths by the rules, with the settings.
def ruff_reports(paths, rules, settings=()):
    run = subprocess.run([sys.executable, "-m", "ruff", "check", "--isolated", "--no-cache", "--output-format", "json",
        "--target-version", RUFF_TARGET, "--select", ",".join(rules), *settings, *paths], stdout=subprocess.PIPE,
        text=True)

    if run.returncode not in (0, RUFF_FOUND):
        fail(f"Ruff could not run and exited {run.returncode}")

    return [at_line(os.path.relpath(found["filename"]), found["location"]["row"], f"{found['code']} {found['message']}")
        for found in json.loads(run.stdout)]


# Checks the Python files, and exits with 1 when one breaks a rule.
def main():
    paths = files_of("Python", PYTHON)
    texts = {path: lines(path) for path in paths}
    trees = {path: parsed(path, text) for path, text in texts.items()}
    pattern = read_pattern()
    openings = [at_line(path, line, f"{word} without an empty line above it")
        for path, tree in trees.items() for line, word in missing_empty_lines(tree, texts[path])]
    comments = [at_line(path, line, f"{name} without a comment above it")
        for path, tree in trees.items() for line, name in missing_comments(tree, texts[path])]
    long = [at_line(path, line, text) for path, tree in trees.items() for line, text in long_functions(tree)]
    shared = [at_line(path, line, text) for path, tree in trees.items() for line, text in global_statements(tree)]
    names = [at_line(path, line, f"class {name} {WRONG_CASE}")
        for path, tree in trees.items() for line, name in wrong_abbreviations(tree, pattern)]
    ruff = ruff_reports(paths, RUFF_RULES) + ruff_reports(paths, [NESTING_RULE], NESTING_SETTINGS)
    print(f"{len(paths)} Python files checked.")
    exit_if_any([
        report_any(openings, "statements that open a block without the empty line they need",
            "Put one empty line above the statement and above its comment."),
        report_any(comments, "classes and functions without a comment", "Say in a comment above each what it does."),
        report_any(long, TOO_LONG, "Count from the def through the last line, with empty lines and comments."),
        report_any(shared, "global statements", "Return the value, or keep it in an object."),
        report_any(names, "names of classes with an abbreviation in the wrong case", ADVICE),
        report_any(ruff, "places that break a rule of Ruff", "https://docs.astral.sh/ruff/rules/"),
    ])
    print(PASSED)


if __name__ == "__main__":
    main()
