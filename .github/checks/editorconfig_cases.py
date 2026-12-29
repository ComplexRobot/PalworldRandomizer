# Usage: python -B .github/checks/editorconfig_cases.py <check>, where <check> is a name in CHECKS, with the
# EditorConfig package from PyPI on the PYTHONPATH and, for each check but format, after text_list.sh listed the tracked
# text files. The job Format runs format, and the job Text checks the others. Runs the check on the clean tree and once
# for each of the cases that its function in CHECKS returns, as planted_cases.py runs them. Each check has cases for a
# file that breaks its settings, and text-format and rust-format also for a setting in .editorconfig that is missing or
# that they do not support. Prints each run's output and each case that did not end as it must, and exits 1 when there
# was one.
import sys

import rust_format
import text_settings
from editorconfig_settings import CONFIG
from file_kinds import CSHARP_FILE, DESKTOP_HOST, MARKDOWN_FILE
from planted_cases import RUST_FILE, Case, append, clean_tree, prepend, python_command, replace, run_cases
from report import fail

RUSTFMT_CONFIG = f"{DESKTOP_HOST}/rustfmt.toml"
LIMIT = 120
CSHARP_NEWLINE = "# New line preferences\ninsert_final_newline = false\n"
RUST_NEWLINE = "[*.rs]\ninsert_final_newline = false\n"
OPERATOR_PLACE = "roslynator_binary_operator_new_line"

# The lines of .editorconfig that give each file the settings of text_settings.REQUIRED.
SETTINGS = {
    "charset": "charset = utf-8\n",
    "end_of_line": "end_of_line = lf\n",
    "indent_style": "indent_style = space\n",
    "indent_size": "indent_size = 4\n",
    "max_line_length": f"max_line_length = {LIMIT}\n",
    "trim_trailing_whitespace": "trim_trailing_whitespace = true\n",
}


# The cases of the check format, which format.sh runs.
def format_cases():
    changed = "::error::dotnet format changed the tracked C# files above."
    return [
        Case("insert_final_newline true for C# files", False,
            [replace(CONFIG, CSHARP_NEWLINE, CSHARP_NEWLINE.replace("false", "true"))], [changed]),
        Case("A C# file that ends in a newline", False, [append([CSHARP_FILE], "\n")[0]], [changed]),
    ]


# The cases of the check rust-format.
def rust_format_cases():
    return [
        Case("insert_final_newline left out for Rust files", False, [replace(CONFIG, RUST_NEWLINE, "[*.rs]\n")],
            [f"{RUST_FILE}: insert_final_newline is missing, not false"]),
        Case("insert_final_newline true for Rust files", False,
            [replace(CONFIG, RUST_NEWLINE, RUST_NEWLINE.replace("false", "true"))],
            [f"{RUST_FILE}: insert_final_newline is 'true', not false"]),
        Case("max_width 100 for rustfmt", False,
            [replace(RUSTFMT_CONFIG, f"max_width = {LIMIT}\n", "max_width = 100\n")],
            [f"{RUST_FILE}: max_width of rustfmt is 100, and .editorconfig asks for {LIMIT}"]),
        Case("tab_spaces 2 for rustfmt", False, [replace(RUSTFMT_CONFIG, "tab_spaces = 4\n", "tab_spaces = 2\n")],
            [f"{RUST_FILE}: tab_spaces of rustfmt is 2, and .editorconfig asks for 4"]),
        Case("A Rust file that ends in a newline", False, [append([RUST_FILE], "\n")[0]],
            ["::error::1 Rust files that rustfmt formats otherwise", RUST_FILE]),
        Case("A brace on a line of its own", False, [replace(RUST_FILE, "fn main() {", "fn main()\n{")],
            ["::error::1 Rust files that rustfmt formats otherwise", RUST_FILE]),
    ]


# A failing case that adds the line to the end of the file at the path, on which editorconfig-checker reports the fault.
def line_case(name, path, line, fault):
    plant, numbers = append([path], f"\n{line}\n")
    return Case(name, False, [plant], [f"::error file={path},line={numbers[path]}::{fault}"])


# A failing case that adds a line to the end of a document, which the search of text_format.sh prints as shown.
def found_case(name, line, shown):
    plant, numbers = append([MARKDOWN_FILE], f"{line}\n")
    return Case(name, False, [plant], [f"{MARKDOWN_FILE}:{numbers[MARKDOWN_FILE]}:{shown}"])


# The cases of the check text-format for the settings that text_settings.py reads.
def settings_cases():
    return [
        *[Case(f"{name} left out", False, [replace(CONFIG, line, "")],
            [f"{MARKDOWN_FILE}: {name} is missing, not {text_settings.REQUIRED[name].description}"])
            for name, line in SETTINGS.items()],
        Case("max_line_length off for a document", False,
            [append([CONFIG], f"\n[{MARKDOWN_FILE}]\nmax_line_length = off\n")[0]],
            [f"{MARKDOWN_FILE}: max_line_length is 'off', not a whole number above zero"]),
        Case("insert_final_newline left out for C# files", False,
            [replace(CONFIG, CSHARP_NEWLINE, "# New line preferences\n")],
            [f"{CSHARP_FILE}: insert_final_newline is missing, not true or false"]),
        Case(f"{OPERATOR_PLACE} after", False,
            [replace(CONFIG, f"{OPERATOR_PLACE} = before\n", f"{OPERATOR_PLACE} = after\n")],
            [f"{CSHARP_FILE}: {OPERATOR_PLACE} is 'after', not before"]),
    ]


# The cases of the check text-format, which text_format.sh runs.
def text_format_cases():
    misindented = "wrong number of left-padding spaces(want multiple of 4)"
    switch = "<!-- editorconfig-checker-" + "disable -->"
    return [
        line_case(f"A line of {LIMIT + 1} characters", MARKDOWN_FILE, "x" * (LIMIT + 1),
            f"line too long ({LIMIT + 1} instead of {LIMIT})"),
        line_case("A line that ends in a space", MARKDOWN_FILE, "ends in a space ", "trailing whitespace"),
        line_case("A line indented by two spaces in a document", MARKDOWN_FILE, "  two spaces", misindented),
        line_case("A line indented by two spaces in a C# file", CSHARP_FILE, "  // two spaces", misindented),
        line_case("A line indented by a tab", MARKDOWN_FILE, "\tindented",
            "wrong indent style found (tabs instead of spaces)"),
        Case("A carriage return at the end of a line", False, [append([MARKDOWN_FILE], "line\r\n")[0]],
            [f"::error file={MARKDOWN_FILE}::not all lines have the correct end of line character"]),
        Case("A byte order mark", False, [prepend(MARKDOWN_FILE, "\ufeff")],
            [f'::error file={MARKDOWN_FILE}::wrong character encoding ("UTF-8-SIG" instead of "utf-8")']),
        found_case("A tab within a line", "one\ttab", "one\ttab"),
        found_case("A carriage return within a line", "one\rreturn", "one"),
        found_case("A comment that switches the tool off", switch, switch),
        Case("A document that the tool takes for a PDF file", False, [prepend(MARKDOWN_FILE, "%PDF-1.7\n")],
            [f"< {MARKDOWN_FILE}"]),
        *settings_cases(),
    ]


# Each check by its name: the command that runs it, the lines that it prints when it passes and the function that
# returns its further cases.
CHECKS = {
    "format": (["bash", ".github/checks/format.sh"], [], format_cases),
    "rust-format": (python_command(rust_format), [rust_format.PASSED], rust_format_cases),
    "text-format": (["bash", ".github/checks/text_format.sh"],
        ["Every text file keeps to its settings in .editorconfig."], text_format_cases),
}


# Runs the cases of the check that the argument names.
def main():
    if len(sys.argv) != 2 or sys.argv[1] not in CHECKS:
        fail(f"Usage: python -B .github/checks/editorconfig_cases.py <check>, where <check> is one of "
            f"{', '.join(CHECKS)}")

    check = sys.argv[1]
    command, passed, cases = CHECKS[check]
    run_cases(check, command, [clean_tree(*passed), *cases()])


if __name__ == "__main__":
    main()
