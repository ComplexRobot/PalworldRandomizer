# Each C# file of files.txt, the tracked files .gitattributes declares text, has a value that dotnet format whitespace
# supports for indent_size and insert_final_newline, the EditorConfig properties that format.sh enforces through it and
# that no other check reads for C# files. Reads them for each C# file from the .editorconfig files with
# editorconfig_settings.py, and fails when one is missing or has another value. Also fails when files.txt lists no C#
# file. Prints the number of files checked and each setting that breaks the rule.
from editorconfig_settings import CONFIG, COUNT, choice, settings
from file_kinds import CSHARP, has_extension
from report import fail, fail_on_any
from text_files import LIST, text_files

SUPPORTED = {"indent_size": COUNT, "insert_final_newline": choice("true", "false")}
PASSED = f"Every C# file has a value for {', '.join(SUPPORTED)} that dotnet format applies."


def main():
    files = [path for path in text_files() if has_extension(path, CSHARP)]
    if not files:
        fail(f"{LIST} lists no C# file")
    unsettled = settings(files, SUPPORTED)[1]
    print(f"{len(files)} C# files checked for the settings that dotnet format applies.")
    fail_on_any(unsettled, f"settings in {CONFIG} that dotnet format does not apply to C# files")
    print(PASSED)


if __name__ == "__main__":
    main()
