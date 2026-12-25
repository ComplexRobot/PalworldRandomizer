# Every file in the commit HEAD names (on a pull request, the merge result actions/checkout checked out) is covered by a
# line in .gitattributes that declares it either text with LF line endings (text: set, eol: lf) or binary (text: unset).
# Asks git for the text and eol attributes of each file with `git check-attr --source HEAD`, which reads the
# .gitattributes files from that commit, so edits to the working tree play no part. Also fails when a .gitattributes has
# a catch-all line, which git shows by giving a text attribute to a probe path that no line for a file type covers, in
# each folder that holds a file; when the commit holds a JavaScript file anywhere, because the build compiles every
# script from TypeScript; when it holds a TypeScript file (.ts, .d.ts, .mts, .cts or .tsx) outside
# PalworldRandomizer.DomRenderer/; and when a publish profile lacks a value of PROFILE_SETTINGS or names a property.
# Prints the number of files checked, how many are text and binary, and each file that breaks the rule.
import posixpath
from xml.etree import ElementTree

from file_kinds import JAVASCRIPT, RENDERER, TYPESCRIPT, has_extension
from git_command import git
from report import exit_if_any, report_any
from text_files import ENCODING, NUL

RENDERER_FOLDER = f"{RENDERER}/"
ATTRIBUTES = ".gitattributes"

# The attributes the check reads, and the values of the attribute text for a file declared text, a file declared
# binary and a file no line covers.
TEXT = "text"
EOL = "eol"
SET = "set"
UNSET = "unset"
UNSPECIFIED = "unspecified"

# What each publish profile sets in its own file. Visual Studio lists no profile without the first, and it tells the
# build no more than the values in the file, in which it leaves a property of the project empty.
PROFILE_SETTINGS = {"PublishProtocol": "FileSystem", "PublishSingleFile": "true"}

# The names of the probe files: one with an extension that names no file type, and one without an extension.
PROBES = ("catch-all-probe.no-file-type", "catch-all-probe")


# The text and eol attributes that the .gitattributes files of HEAD give each path, by path and then by attribute.
def attributes(paths):
    output = git("check-attr", "--source", "HEAD", "-z", "--stdin", TEXT, EOL, data=NUL.join(paths).encode(ENCODING))
    fields = output.decode(ENCODING).split(NUL)
    values = {(path, name): value for path, name, value in zip(fields[::3], fields[1::3], fields[2::3])}
    return {path: {name: values[path, name] for name in (TEXT, EOL)} for path in paths}


# Whether the attributes declare a file text with LF line endings or binary.
def declared(attributes_of_file):
    text = attributes_of_file[TEXT]
    return text == UNSET or (text == SET and attributes_of_file[EOL] == "lf")


# What is wrong with attributes that do not declare a file text with LF line endings or binary.
def problem(attributes_of_file):
    text = attributes_of_file[TEXT]

    if text == SET:
        return f"declared text without eol=lf (eol: {attributes_of_file[EOL]})"

    if text == UNSPECIFIED:
        return f"no line in {ATTRIBUTES} covers this file"

    if text == "auto":
        return "declared text=auto, not text eol=lf or binary"

    return f"text attribute has the value {text}"


# A report of each probe path, in each folder that holds one of the paths, that a line of a .gitattributes covers.
def covered_probes(paths):
    probes = [posixpath.join(folder, probe) for folder in sorted({posixpath.dirname(path) for path in paths})
        for probe in PROBES]
    by_probe = attributes(probes)
    return [f"{probe}: a catch-all line covers this path, which names no file type (text: {by_probe[probe][TEXT]})"
        for probe in probes if by_probe[probe][TEXT] != UNSPECIFIED]


# What is wrong with the publish profile at the path.
def profile_faults(path):
    profile = ElementTree.parse(path)
    values = {element.tag: element.text or "" for element in profile.iterfind("PropertyGroup/*")}
    missing = [f"{path}: {name} is not {value}" for name, value in PROFILE_SETTINGS.items()
        if values.get(name) != value]
    return missing + [f"{path}: {name} names a property" for name, value in values.items() if "$(" in value]


# The paths of the files in HEAD.
def files_in_head():
    tree = git("ls-tree", "-r", "-z", "--name-only", "HEAD").decode(ENCODING)
    return [path for path in tree.split(NUL) if path]


# Checks the files in HEAD, and exits with 1 when one breaks a rule.
def main():
    paths = files_in_head()
    by_path = attributes(paths)
    offenders = [f"{path}: {problem(by_path[path])}" for path in paths if not declared(by_path[path])]
    text = sum(1 for path in paths if declared(by_path[path]) and by_path[path][TEXT] == SET)
    print(f"{len(paths)} files checked: {text} declared text, {len(paths) - len(offenders) - text} declared binary.")
    javascript = [path for path in paths if has_extension(path, JAVASCRIPT)]
    print(f"{len(paths)} files checked for JavaScript.")
    other_files = [path for path in paths if not path.startswith(RENDERER_FOLDER)]
    typescript = [f"{path}: TypeScript outside {RENDERER_FOLDER}, where TypeScript belongs" for path in other_files
        if has_extension(path, TYPESCRIPT)]
    print(f"{len(other_files)} files outside {RENDERER_FOLDER} checked for TypeScript.")
    profiles = [fault for path in paths if path.endswith(".pubxml") for fault in profile_faults(path)]
    exit_if_any([
        report_any(javascript, "JavaScript files, where the build compiles every script from TypeScript"),
        report_any(typescript, f"TypeScript files outside {RENDERER_FOLDER}, the one project that compiles TypeScript"),
        report_any(profiles, "values of publish profiles with which Visual Studio publishes wrongly"),
        report_any(covered_probes(paths), f"probe paths that a catch-all line covers. {ATTRIBUTES} must name each file "
            "type, with no catch-all line"),
        report_any(offenders, "files are not declared text eol=lf or binary", f"Add a line for that file type to "
            f"{ATTRIBUTES}: `*.ext text eol=lf` or `*.ext binary`, or the exact name for a file without an extension."),
    ])
    print(f"Every file is declared text eol=lf or binary by its own line in {ATTRIBUTES}, and none is JavaScript.")
    print(f"No TypeScript file lies outside {RENDERER_FOLDER}.")


if __name__ == "__main__":
    main()
