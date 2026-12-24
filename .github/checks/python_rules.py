# Usage: python -B .github/checks/python_rules.py, with ruff from PyPI on the PYTHONPATH.
# Fails on each place in a Python file of files.txt, the tracked files .gitattributes declares text, that breaks a rule
# of CODING_STANDARDS.md. The ast module of Python finds the statements that open a block without an empty line above
# them, the classes and functions without a comment above them and the abbreviations in the wrong case in the names of
# classes. Ruff finds the breaks of RUFF_RULES. Fails also when files.txt lists no Python file and when a file has a
# syntax error.
import ast
import json
import os
import subprocess
import sys

from abbreviation_pattern import read_pattern
from file_kinds import PYTHON, has_extension
from report import at_line, exit_if_any, fail, report_any
from text_files import LIST, lines, text_files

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


# What Ruff reports for the files at the paths.
def ruff_reports(paths):
    run = subprocess.run([sys.executable, "-m", "ruff", "check", "--isolated", "--no-cache", "--output-format", "json",
        "--target-version", RUFF_TARGET, "--select", ",".join(RUFF_RULES), *paths], stdout=subprocess.PIPE, text=True)

    if run.returncode not in (0, RUFF_FOUND):
        fail(f"Ruff could not run and exited {run.returncode}")

    return [at_line(os.path.relpath(found["filename"]), found["location"]["row"], f"{found['code']} {found['message']}")
        for found in json.loads(run.stdout)]


# Checks the Python files, and exits with 1 when one breaks a rule.
def main():
    paths = [path for path in text_files() if has_extension(path, PYTHON)]

    if not paths:
        fail(f"{LIST} lists no Python file")

    texts = {path: lines(path) for path in paths}
    trees = {path: parsed(path, text) for path, text in texts.items()}
    pattern = read_pattern()
    openings = [at_line(path, line, f"{word} without an empty line above it")
        for path, tree in trees.items() for line, word in missing_empty_lines(tree, texts[path])]
    comments = [at_line(path, line, f"{name} without a comment above it")
        for path, tree in trees.items() for line, name in missing_comments(tree, texts[path])]
    names = [at_line(path, line, f"class {name} holds an abbreviation in the wrong case")
        for path, tree in trees.items() for line, name in wrong_abbreviations(tree, pattern)]
    print(f"{len(paths)} Python files checked.")
    exit_if_any([
        report_any(openings, "statements that open a block without the empty line they need",
            "Put one empty line above the statement and above its comment."),
        report_any(comments, "classes and functions without a comment", "Say in a comment above each what it does."),
        report_any(names, "names of classes with an abbreviation in the wrong case",
            "Case an abbreviation as a word, as in HtmlTag, keep both capitals of one with two letters, as in UIColor, "
            "and write Id and Ok."),
        report_any(ruff_reports(paths), "places that break a rule of Ruff", "https://docs.astral.sh/ruff/rules/"),
    ])
    print(PASSED)


if __name__ == "__main__":
    main()
