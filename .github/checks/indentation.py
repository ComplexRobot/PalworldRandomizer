# No tab in any file of files.txt (the tracked files .gitattributes declares text) whose indent_style is space, and in
# each of those files except C# leading spaces in multiples of its indent_size. Leaves out TypeScript files, whose
# indentation the lint of PalworldRandomizer.DomRenderer judges. Reads indent_style for every other file of files.txt
# and indent_size for those it judges from the .editorconfig files with editorconfig_settings.py, and fails when
# indent_style is neither space nor unset or indent_size is not a whole number above zero, either of them missing
# included. A file whose indent_style is unset, such as LICENSE, is not judged.
from editorconfig_settings import CONFIG, COUNT, choice, settings
from file_kinds import CSHARP, RENDERER, TYPESCRIPT, has_extension
from report import exit_if_any, report_any
from text_files import broken_lines, text_files

STYLE = "indent_style"
SIZE = "indent_size"
SPACE = "space"
TAB = "\t"
PASSED = (f"No tab in a file whose {STYLE} is {SPACE}, and outside C# every indentation is a multiple of the {SIZE} of "
    "its file.")


# The number of spaces that start the line.
def leading_spaces(line):
    return len(line) - len(line.lstrip(" "))


# The reports of the lines of the file at the path that hold a tab.
def tabs(path):
    return broken_lines(path, lambda line: TAB in line, lambda line: f"tab character: {line!r}")


# The reports of the lines of the file at the path whose leading spaces are no multiple of the size.
def misindented(path, size):
    return broken_lines(path, lambda line: leading_spaces(line) % size,
        lambda line: f"{leading_spaces(line)} leading spaces: {line!r}")


# Checks the indentation of the text files, and exits with 1 when one breaks it.
def main():
    paths = text_files()
    typescript = [path for path in paths if has_extension(path, TYPESCRIPT)]
    styles, unsettled = settings([path for path in paths if path not in typescript], {STYLE: choice(SPACE, "unset")})
    spaced = [path for path in styles if styles[path][STYLE] == SPACE]
    sizes, unsized = settings([path for path in spaced if not has_extension(path, CSHARP)], {SIZE: COUNT})
    broken = [report for path in spaced for report in tabs(path)]
    broken += [report for path in sizes for report in misindented(path, sizes[path][SIZE])]
    print(f"{len(spaced)} text files with {STYLE} {SPACE} checked. {len(typescript)} TypeScript files left to the lint "
        f"of {RENDERER}.")
    exit_if_any([
        report_any(unsettled + unsized, f"indentation settings in {CONFIG} that the check does not support"),
        report_any(broken, "indentation problems"),
    ])
    print(PASSED)


if __name__ == "__main__":
    main()
