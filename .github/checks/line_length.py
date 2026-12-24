# No line longer than the max_line_length that .editorconfig gives the file in any file of files.txt, the tracked files
# .gitattributes declares text. Reads max_line_length for each of them from the .editorconfig files with
# editorconfig_settings.py, and fails when it is missing or neither off nor a whole number above zero. Only the npm
# lockfile that npm writes for the TypeScript renderer may have off, which leaves it unchecked. Fails when that lockfile
# is not in the list, so the exception cannot outlive the file.
from editorconfig_settings import CONFIG, COUNT, Supported, settings
from file_kinds import NPM_LOCKFILE
from report import exit_if_any, print_error, report_any
from text_files import broken_lines, text_files

PROPERTY = "max_line_length"
OFF = "off"
PASSED = f"No line longer than the {PROPERTY} of its file in any text file, and only {NPM_LOCKFILE} may have {OFF}."


# Reads max_line_length as off or the length as a number.
def read_limit(value):
    return OFF if value == OFF else COUNT.read(value)


LIMIT = Supported(read_limit, f"{OFF} or {COUNT.description}")


# The reports of the lines of the file at the path that are longer than the limit.
def long_lines(path, limit):
    return broken_lines(path, lambda line: len(line) > limit,
        lambda line: f"{len(line)} characters, over {limit}: {line.strip()}")


# Checks the lines of every text file, and exits with 1 when one is too long.
def main():
    files = text_files()
    limits, unsettled = settings(files, {PROPERTY: LIMIT})
    unchecked = [path for path in limits if limits[path][PROPERTY] == OFF]
    unsettled += [f"{path}: {PROPERTY} is {OFF}, which only {NPM_LOCKFILE} may have" for path in unchecked
        if path != NPM_LOCKFILE]
    broken = [report for path in limits if path not in unchecked
        for report in long_lines(path, limits[path][PROPERTY])]
    print(f"{len(files)} text files checked.")
    lockfile_missing = NPM_LOCKFILE not in files

    if lockfile_missing:
        print_error(f"{NPM_LOCKFILE}, the one file that may have {PROPERTY} = {OFF}, is not a tracked text file")
    exit_if_any([
        lockfile_missing,
        report_any(unsettled, f"{PROPERTY} settings in {CONFIG} that the check does not support"),
        report_any(broken, f"lines longer than the {PROPERTY} of their file in text files"),
    ])
    print(PASSED)


if __name__ == "__main__":
    main()
