# Each C# file of files.txt, the tracked files .gitattributes declares text, has a value that dotnet format whitespace
# supports for each EditorConfig property that format.sh enforces through it: indent_style, indent_size, end_of_line,
# charset and insert_final_newline. Reads them for each C# file from the .editorconfig files committed in HEAD with
# editorconfig_settings.py, and fails when one is missing or has another value. Also fails when files.txt lists no C#
# file. Prints the number of files checked and each setting that breaks the rule.
import sys

from editorconfig_settings import CONFIG, choice, count, settings
from text_files import text_files

SUPPORTED = {
    "indent_style": (choice("space", "tab"), "space or tab"),
    "indent_size": (count, "a whole number above zero"),
    "end_of_line": (choice("lf", "crlf", "cr"), "lf, crlf or cr"),
    "charset": (choice("latin1", "utf-8", "utf-8-bom", "utf-16be", "utf-16le"),
        "latin1, utf-8, utf-8-bom, utf-16be or utf-16le"),
    "insert_final_newline": (choice("true", "false"), "true or false"),
}

files = [path for path in text_files() if path.lower().endswith(".cs")]
if not files:
    print("::error::files.txt lists no C# file")
    sys.exit(1)
unsettled = settings(files, SUPPORTED)[1]
print(f"{len(files)} C# files checked for the settings that dotnet format applies.")
if unsettled:
    print(f"::error::{len(unsettled)} settings in {CONFIG} that dotnet format does not apply to C# files")
    print("\n".join(unsettled))
    sys.exit(1)
print(f"Every C# file has a value for {', '.join(SUPPORTED)} that dotnet format applies.")
