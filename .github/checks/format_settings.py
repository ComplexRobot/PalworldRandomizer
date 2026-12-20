# Each C# file of files.txt, the tracked files .gitattributes declares text, has a value that its checks support for
# each EditorConfig property in SUPPORTED: indent_style, indent_size, end_of_line, charset and insert_final_newline,
# which format.sh enforces through dotnet format whitespace, the placement of the operator of a wrapped binary
# expression, which RCS0027 and the csharp-rules rule coalesce-shift-placement enforce at the start of the line, and the
# IDs whose suppressions the csharp-rules rule unnecessary-suppressions leaves alone, none. Reads them for each C# file
# from the .editorconfig files committed in HEAD with editorconfig_settings.py, and fails when one is missing or has
# another value. Also fails when files.txt lists no C# file. Prints the number of files checked and each setting that
# breaks the rule.
import sys

from editorconfig_settings import CONFIG, choice, count, settings
from text_files import text_files


# A reader of a .NET property whose value must be the one given, with or without a severity after a colon.
def dotnet_value(supported):
    return lambda value: choice(supported)(value.split(":")[0].strip())


SUPPORTED = {
    "indent_style": (choice("space", "tab"), "space or tab"),
    "indent_size": (count, "a whole number above zero"),
    "end_of_line": (choice("lf", "crlf", "cr"), "lf, crlf or cr"),
    "charset": (choice("latin1", "utf-8", "utf-8-bom", "utf-16be", "utf-16le"),
        "latin1, utf-8, utf-8-bom, utf-16be or utf-16le"),
    "insert_final_newline": (choice("true", "false"), "true or false"),
    "dotnet_style_operator_placement_when_wrapping": (dotnet_value("beginning_of_line"), "beginning_of_line"),
    "roslynator_binary_operator_new_line": (dotnet_value("before"), "before"),
    "dotnet_remove_unnecessary_suppression_exclusions": (dotnet_value("none"), "none"),
}

files = [path for path in text_files() if path.lower().endswith(".cs")]
if not files:
    print("::error::files.txt lists no C# file")
    sys.exit(1)
unsettled = settings(files, SUPPORTED)[1]
print(f"{len(files)} C# files checked for the settings that their checks support.")
if unsettled:
    print(f"::error::{len(unsettled)} settings in {CONFIG} that the checks of C# files do not support")
    print("\n".join(unsettled))
    sys.exit(1)
print(f"Every C# file has a value for {', '.join(SUPPORTED)} that its checks support.")
