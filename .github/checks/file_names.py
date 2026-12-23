# The casing of the names of the files that neither the TypeScript lint nor the C# rule one-type-per-file reads: Python
# and shell scripts in snake_case, GitHub workflows in kebab-case and every other file in PascalCase. And the casing of
# the names of the folders of all files: Python packages in snake_case, other folders in PascalCase inside the projects
# PalworldRandomizer.* and in kebab-case outside them. The names of DICTATED_NAMES, the paths of DICTATED_PATHS and the
# folders of DICTATED_FOLDERS come from a tool, a standard or the maker of the file and pass.
import posixpath
import re

from file_kinds import CSHARP, PYTHON, SHELL, has_extension

WORKFLOWS_FOLDER = ".github/workflows"

# The start of the name of each project's folder, and the file that makes a folder a Python package.
PROJECT_START = "PalworldRandomizer."
PACKAGE_FILE = "__init__.py"

# The extensions of the files whose names another rule judges: C# by one-type-per-file and TypeScript by the lint.
JUDGED_ELSEWHERE = (*CSHARP, ".ts", ".tsx")

# Each casing by its name, as the pattern of a file name without its extension.
SNAKE_CASE = "snake_case"
KEBAB_CASE = "kebab-case"
PASCAL_CASE = "PascalCase"
CASINGS = {
    SNAKE_CASE: re.compile(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*"),
    KEBAB_CASE: re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"),
    PASCAL_CASE: re.compile(r"[A-Z][A-Za-z0-9]*"),
}

DICTATED_NAMES = {
    # Git and EditorConfig.
    ".gitattributes", ".gitignore", ".gitmodules", ".editorconfig",
    # The .NET SDK and MSBuild.
    "global.json", "launchSettings.json", "runtimeconfig.template.json", "Directory.Build.props",
    "Directory.Packages.props",
    # npm and TypeScript.
    "package.json", "package-lock.json", "tsconfig.json",
    # Cargo, Clippy, rustfmt, cargo-deny and Tauri.
    "main.rs", "build.rs", "clippy.toml", "rustfmt.toml", "deny.toml", "tauri.conf.json",
    # Python, for the file that makes a folder a package.
    PACKAGE_FILE,
    # Web servers, for the page of a folder.
    "index.html",
    # Apple, for the spelling of its system.
    "macOS.pubxml",
    # The makers of the fonts, for a font and for the licenses.
    "FluentSystemIcons-Regular.ttf", "FluentSystemIcons-Regular-LICENSE.txt", "NotoSansCJK-LICENSE.txt",
    "NotoSansThai-LICENSE.txt",
    # The custom of code hosts, for a document in capitals.
    "CODING_STANDARDS.md",
}

DICTATED_PATHS = [
    # The configuration of Cargo in its own folder.
    re.compile(r"(?:.+/)?\.cargo/config\.toml"),
    # The project of an assembly, which has the name of the app and that of its part.
    re.compile(r"(?:.+/)?PalworldRandomizer\.[A-Z][A-Za-z0-9]*\.csproj"),
    # The texts of a language under its code: the language, with its script or its region where it needs one.
    re.compile(r"PalworldRandomizer\.Core/Metadata/Locales/[a-z]{2,3}(?:-[A-Z][a-z]{3})?(?:-[A-Z]{2})?\.yml"),
    # The definition of an action in its own folder.
    re.compile(r"\.github/actions/[a-z][a-z0-9]*(?:-[a-z0-9]+)*/action\.yml"),
]

DICTATED_FOLDERS = {
    # GitHub, which reads the workflows of a repo from it.
    ".github",
    # Cargo, which reads its configuration from it and by default the source code of a package.
    "PalworldRandomizer.Tauri/.cargo", "PalworldRandomizer.Tauri/src",
    # Tauri, which by default reads the capabilities of the app from it.
    "PalworldRandomizer.Tauri/capabilities",
    # The .NET SDK, which publishes the .NET runtime of the browser app to it.
    "PalworldRandomizer.DomRenderer/Browser/_framework",
}

# The folder of a project at the root, which has the name of its assembly.
PROJECT_FOLDER = re.compile(r"PalworldRandomizer(?:\.[A-Z][A-Za-z0-9]*)+")


# The name of the casing that the file at the path must have.
def casing_of(path):
    if has_extension(path, PYTHON + SHELL):
        return SNAKE_CASE
    return KEBAB_CASE if posixpath.dirname(path) == WORKFLOWS_FOLDER else PASCAL_CASE


# Whether a tool, a standard or the maker of the file at the path dictates its name.
def is_dictated(path):
    return posixpath.basename(path) in DICTATED_NAMES or any(allowed.fullmatch(path) for allowed in DICTATED_PATHS)


# Whether the name of the file at the path has its casing or is dictated.
def is_well_named(path):
    stem = posixpath.splitext(posixpath.basename(path))[0]
    return is_dictated(path) or CASINGS[casing_of(path)].fullmatch(stem) is not None


# Each folder on the paths, also one that holds only folders, once and in order.
def folders_of(paths):
    parts = [posixpath.dirname(path).split("/") for path in paths if posixpath.dirname(path)]
    return sorted({"/".join(names[:end]) for names in parts for end in range(1, len(names) + 1)})


# The name of the casing that the folder must have, given the folders that are Python packages.
def casing_of_folder(folder, packages):
    if folder in packages:
        return SNAKE_CASE
    return PASCAL_CASE if folder.startswith(PROJECT_START) else KEBAB_CASE


# Whether the name of the folder has the casing, is dictated or is that of a project.
def is_well_named_folder(folder, casing):
    is_allowed = folder in DICTATED_FOLDERS or PROJECT_FOLDER.fullmatch(folder) is not None
    return is_allowed or CASINGS[casing].fullmatch(posixpath.basename(folder)) is not None


# The numbers of the files and of the folders among the paths that this check judges, and a report of each whose name
# has another casing, in which a folder ends with a slash.
def misnamed(paths):
    judged = [path for path in paths if not has_extension(path, JUDGED_ELSEWHERE)]
    files = [f"{path}: not in {casing_of(path)}" for path in judged if not is_well_named(path)]
    packages = {posixpath.dirname(path) for path in paths if posixpath.basename(path) == PACKAGE_FILE}
    casings = {folder: casing_of_folder(folder, packages) for folder in folders_of(paths)}
    folders = [f"{folder}/: not in {casing}" for folder, casing in casings.items()
        if not is_well_named_folder(folder, casing)]
    return len(judged), len(casings), files + folders
