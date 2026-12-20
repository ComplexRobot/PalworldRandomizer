# Each C# file of files.txt, the tracked files .gitattributes declares text, has a value that its checks support for
# each EditorConfig property in SUPPORTED: indent_size and insert_final_newline, which format.sh enforces through
# dotnet format whitespace and no other check reads for C# files, the placement of the operator of a wrapped binary
# expression, which RCS0027 and the csharp-rules rule coalesce-shift-attribute-placement enforce at the start of the
# line, and the IDs whose suppressions the csharp-rules rule unnecessary-suppressions leaves alone, none. Reads them
# for each C# file from the .editorconfig files with editorconfig_settings.py, and fails when one is missing or has
# another value. Also fails when files.txt lists no C# file. Prints the number of files checked and each setting that
# breaks the rule.
from editorconfig_settings import CONFIG, COUNT, Supported, choice, settings
from file_kinds import CSHARP, has_extension
from report import fail, fail_on_any
from text_files import LIST, text_files


# The value of a .NET property that is the one given, with or without a severity after a colon.
def dotnet_value(supported):
    return Supported(lambda value: choice(supported).read(value.split(":")[0].strip()), supported)


SUPPORTED = {
    "indent_size": COUNT,
    "insert_final_newline": choice("true", "false"),
    "dotnet_style_operator_placement_when_wrapping": dotnet_value("beginning_of_line"),
    "roslynator_binary_operator_new_line": dotnet_value("before"),
    "dotnet_remove_unnecessary_suppression_exclusions": dotnet_value("none"),
}
PASSED = f"Every C# file has a value for {', '.join(SUPPORTED)} that its checks support."


def main():
    files = [path for path in text_files() if has_extension(path, CSHARP)]
    if not files:
        fail(f"{LIST} lists no C# file")
    unsettled = settings(files, SUPPORTED)[1]
    print(f"{len(files)} C# files checked for the settings that their checks support.")
    fail_on_any(unsettled, f"settings in {CONFIG} that the checks of C# files do not support")
    print(PASSED)


if __name__ == "__main__":
    main()
