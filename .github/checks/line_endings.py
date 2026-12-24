# No carriage return and no UTF-8 byte order mark in any file of files.txt, the tracked files .gitattributes declares
# text, which .editorconfig must give end_of_line = lf and charset = utf-8. Reads both settings for each file from the
# .editorconfig files with editorconfig_settings.py, and fails when either is missing or has any other value, the only
# ones the check supports. Prints the number of files checked and each file that breaks a rule, with its number of
# carriage returns.
import codecs

from editorconfig_settings import CONFIG, choice, settings
from report import exit_if_any, report_any
from text_files import text_files

LINE_END = "end_of_line"
CHARSET = "charset"
SUPPORTED = {LINE_END: choice("lf"), CHARSET: choice("utf-8")}
CARRIAGE_RETURN = b"\r"
PASSED = (f"Every text file has {LINE_END} = lf and {CHARSET} = utf-8, and none holds a carriage return or starts "
    "with a byte order mark.")


# The bytes of the file at the path.
def read_bytes(path):
    with open(path, "rb") as file:
        return file.read()


# Checks every text file, and exits with 1 when one has a carriage return or a byte order mark.
def main():
    files = text_files()
    unsettled = settings(files, SUPPORTED)[1]
    contents = {path: read_bytes(path) for path in files}
    returns = [f"{path}: {data.count(CARRIAGE_RETURN)} carriage returns" for path, data in contents.items()
        if CARRIAGE_RETURN in data]
    marked = [path for path, data in contents.items() if data.startswith(codecs.BOM_UTF8)]
    print(f"{len(files)} text files checked.")
    exit_if_any([
        report_any(unsettled, f"{LINE_END} and {CHARSET} settings in {CONFIG} that the check does not support"),
        report_any(returns, "files hold a carriage return"),
        report_any(marked, "files start with a byte order mark"),
    ])
    print(PASSED)


if __name__ == "__main__":
    main()
