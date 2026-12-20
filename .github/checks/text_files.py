# The tracked files .gitattributes declares text, which the step "List the tracked text files" of tests.yml writes to
# files.txt in RUNNER_TEMP, one path to a line.
import os


def text_files():
    with open(os.path.join(os.environ["RUNNER_TEMP"], "files.txt"), encoding="utf-8") as list_file:
        return [line.strip() for line in list_file]
