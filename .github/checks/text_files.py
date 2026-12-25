# The tracked files .gitattributes declares text, which the step "List the tracked text files" of tests.yml writes to
# files.txt in RUNNER_TEMP with git ls-files -z, each path followed by a NUL character, and the text of such a file.
import os

from file_kinds import has_extension
from report import at_line, fail

LIST = "files.txt"
ENCODING = "utf-8"
NUL = "\0"


# The paths that files.txt lists. Fails when it lists none.
def text_files():
    with open(os.path.join(os.environ["RUNNER_TEMP"], LIST), encoding=ENCODING, newline="") as list_file:
        paths = [path for path in list_file.read().split(NUL) if path]

    if not paths:
        fail(f"{LIST} lists no text file")
    return paths


# The paths that files.txt lists for the language, whose files have one of the extensions. Fails when it lists none.
def files_of(language, extensions):
    paths = [path for path in text_files() if has_extension(path, extensions)]

    if not paths:
        fail(f"{LIST} lists no {language} file")
    return paths


# The text of the file at the path, with its line breaks as they are.
def read(path):
    with open(path, encoding=ENCODING, newline="") as file:
        return file.read()


# Writes the text to the file at the path, with its line breaks as they are.
def write(path, text):
    with open(path, "w", encoding=ENCODING, newline="") as file:
        file.write(text)


# The lines of the text file at the path.
def lines(path):
    with open(path, encoding=ENCODING) as file:
        return file.read().split("\n")


# A report of each line of the text file at the path that breaks a rule: breaks tells whether a line does, and describe
# gives the text of its report.
def broken_lines(path, breaks, describe):
    return [at_line(path, number, describe(line)) for number, line in enumerate(lines(path), 1) if breaks(line)]
