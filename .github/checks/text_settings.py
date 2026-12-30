# Each file of files.txt, the tracked files .gitattributes declares text, has a value that its checks support for each
# EditorConfig property that they read. editorconfig-checker judges nothing of a file without the property. Reads the
# .editorconfig files with editorconfig_settings.py, and fails when a value is missing or another one. REQUIRED holds
# the properties of every file and CSHARP_REQUIRED those that a C# file needs as well: insert_final_newline, which
# dotnet format whitespace enforces, and the placement of the operator of a wrapped binary expression, which RCS0027 and
# the csharp-rules rule coalesce-shift-attribute-placement enforce at the start of the line. EXCEPTIONS holds the other
# values of the files that a tool or a foundation wrote. Fails also when files.txt leaves out one of these, so that no
# exception outlives its file.
from editorconfig_settings import CONFIG, COUNT, Supported, choice, file_settings
from file_kinds import CSHARP, DESKTOP_HOST, LICENSE, NATIVE_PART, NPM_LOCKFILE, has_extension
from report import exit_if_any, report_any
from text_files import LIST, text_files


# The value of a .NET property that is the one given, with or without a severity after a colon.
def dotnet_value(supported):
    return Supported(lambda value: choice(supported).read(value.split(":")[0].strip()), supported)


REQUIRED = {
    "charset": choice("utf-8"),
    "end_of_line": choice("lf"),
    "indent_style": choice("space"),
    "indent_size": COUNT,
    "max_line_length": COUNT,
    "trim_trailing_whitespace": choice("true"),
}
CSHARP_REQUIRED = {
    "insert_final_newline": choice("true", "false"),
    "dotnet_style_operator_placement_when_wrapping": dotnet_value("beginning_of_line"),
    "roslynator_binary_operator_new_line": dotnet_value("before"),
}
ANY_INDENTATION = {"indent_style": choice("unset"), "indent_size": choice("unset")}
EXCEPTIONS = {
    NPM_LOCKFILE: {"max_line_length": choice("off")},
    f"{DESKTOP_HOST}/Cargo.lock": ANY_INDENTATION,
    f"{NATIVE_PART}/Cargo.lock": ANY_INDENTATION,
    LICENSE: ANY_INDENTATION,
}


# The properties that the file at the path needs, with the values that its checks support.
def properties_of(path):
    csharp = CSHARP_REQUIRED if has_extension(path, CSHARP) else {}
    return {**REQUIRED, **csharp, **EXCEPTIONS.get(path, {})}


# Checks the settings of every text file, and exits with 1 when one of them is not supported.
def main():
    files = text_files()
    unsettled = [line for path in files for line in file_settings(path, properties_of(path))[1]]
    print(f"{len(files)} text files checked for the settings that their checks support.")
    exit_if_any([
        report_any(unsettled, f"settings in {CONFIG} that the checks of the files do not support"),
        report_any([path for path in EXCEPTIONS if path not in files],
            f"files with settings of their own in text_settings.py that {LIST} does not list"),
    ])


if __name__ == "__main__":
    main()
