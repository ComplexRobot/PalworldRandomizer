# No line ending in a space or tab in any file of files.txt, the tracked files .gitattributes declares text, and
# trim_trailing_whitespace = true for every one of them in .editorconfig. Reads the settings with
# editorconfig_settings.py, so nested files and every section form count. A value that is missing or anything but true
# fails, so no section can switch the rule off. Also fails when files.txt is empty or when the library cannot read an
# .editorconfig. Prints the number of files checked and each file or line that breaks a rule.
from editorconfig_settings import CONFIG, choice, settings
from report import exit_if_any, report_any
from text_files import broken_lines, text_files

PROPERTY = "trim_trailing_whitespace"
TRAILING = (" ", "\t")
PASSED = f"{PROPERTY} is true for every text file, and no line ends in a space or tab."


# Checks the lines of every text file, and exits with 1 when one ends in a space or tab.
def main():
    files = text_files()
    unsettled = settings(files, {PROPERTY: choice("true")})[1]
    broken = [report for path in files for report in broken_lines(path, lambda line: line.endswith(TRAILING),
        lambda line: f"ends in a space or tab: {line!r}")]
    print(f"{len(files)} text files checked.")
    exit_if_any([
        report_any(unsettled, f"text files do not have {PROPERTY} = true in {CONFIG}"),
        report_any(broken, "lines end in a space or tab in text files"),
    ])
    print(PASSED)


if __name__ == "__main__":
    main()
