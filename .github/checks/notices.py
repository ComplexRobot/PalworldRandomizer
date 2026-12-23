# Usage: python -B .github/checks/notices.py <browser or desktop> [file], after the publish of that app. The desktop app
# needs Cargo too.
# Fails when the file Notices.txt, whose licenses and notices the Settings page of the app shows, or the file given in
# its place, leaves out something of others that the app ships:
# - a file in the folders Fonts and Pictures of the page, but for the icon of the app and the style sheets;
# - a NuGet package with a file for the app, as the list that NuGet made for the app and its system says;
# - an npm package that a script of the page imports, or one that such a package needs, as package-lock.json says;
# - in the desktop app a crate that Cargo links into the host, the standard library of Rust, and the part of .NET that
#   starts the app's process;
# - in the browser app .NET itself and the parts of its runtime that the notices of .NET leave out.
# Fails too when the page holds a license file of its own. Prints how large the file is, and how large when compressed.
import json
import re
import subprocess
import sys
import zlib
from pathlib import Path

from file_kinds import NPM_LOCKFILE, RENDERER
from report import exit_if_any, fail, report_any

NOTICES = "Assets/Notices.txt"
BUILD = Path(".build/Release")
HOST = Path("PalworldRandomizer.Tauri")

# The project, the published page and the folders with the scripts of each app.
APPS = {
    "browser": ("PalworldRandomizer.Browser", Path(".publish/Browser/wwwroot"), ("Browser", "Renderer", "UI")),
    "desktop": ("PalworldRandomizer.AppProcess", BUILD / "PalworldRandomizer.AppProcess/obj/page",
        ("Tauri", "Renderer", "UI")),
}

# The parts of Rust and .NET that each app ships beside its crates and packages.
PARTS = {
    "browser": ["Microsoft.NETCore.App.Runtime.Mono.multithread.browser-wasm", "Emscripten", "musl", "compiler-rt",
        "libc++", "libc++abi", "libunwind", "dlmalloc", "NetBSD bsearch", "Boehm GC",
        "giconv of Mono", "JSIL", "wasm-feature-detect"],
    "desktop": ["Rust standard library", ".NET app host"],
}

# The kinds of files that a NuGet package can bring into an app, and the name of the empty file that stands for none.
PACKAGE_FILES = ("runtime", "native", "resource")
NO_FILE = "_._"

# The folders with fonts and pictures, the one file in them that is the project's own, in small letters, and the endings
# of the files that are no asset themselves: style sheets and the compressed copies that the publish makes.
ASSET_FOLDERS = ("Fonts", "Pictures")
OWN_ASSETS = {"pictures/icon.ico"}
OTHER_ENDINGS = {".css", ".br", ".gz"}

# An import of a package in a script, with the name of the package, and the first characters of the version of a crate.
IMPORT = re.compile(r'^(?:import (?!type )|\} )[^"]*"((?:@[^/"]+/)?[^./"@][^/":]*)(?:/[^"]*)?";', re.MULTILINE)
LINKED_CRATE = re.compile(r"^(\S+) v(\S+)")


# The fonts and pictures of the page, by their paths in its folder Assets.
def assets(page):
    root = page / "Assets"
    paths = [path for folder in ASSET_FOLDERS for path in (root / folder).rglob("*") if path.is_file()]
    names = {path.relative_to(root).as_posix() for path in paths if path.suffix not in OTHER_ENDINGS}
    return sorted(name for name in names if name.lower() not in OWN_ASSETS)


# The NuGet packages with a file for the app of the project, each as its name and version. A target with a slash in its
# name is one for a single system.
def packages(project):
    targets = json.loads((BUILD / project / "obj/project.assets.json").read_text(encoding="utf-8"))["targets"]
    return sorted({name.replace("/", " ") for target, libraries in targets.items() if "/" in target
        for name, library in libraries.items() if library["type"] == "package"
        and any(Path(file).name != NO_FILE for kind in PACKAGE_FILES for file in library.get(kind, {}))})


# The npm packages that the scripts in the folders of the renderer import, and those that they need, as their names and
# versions.
def modules(folders):
    locked = json.loads(Path(NPM_LOCKFILE).read_text(encoding="utf-8"))["packages"]
    scripts = [path for folder in folders for path in Path(RENDERER, folder).rglob("*.ts*")
        if ".test." not in path.name]
    needed = {name for path in scripts for name in IMPORT.findall(path.read_text(encoding="utf-8"))
        if name in locked[""]["dependencies"]}
    waiting = list(needed)

    while waiting:
        others = set(locked[f"node_modules/{waiting.pop()}"].get("dependencies", {})) - needed
        needed |= others
        waiting += others

    return sorted(f"{name} {locked[f'node_modules/{name}']['version']}" for name in needed)


# What the command prints in the folder of the desktop host.
def output_of(*command):
    return subprocess.run(command, cwd=HOST, check=True, stdout=subprocess.PIPE, encoding="utf-8").stdout


# The crates that Cargo links into the host for the present system, each as its name and version, without the host.
def crates():
    system = re.search(r"^host: (\S+)$", output_of("rustc", "-vV"), re.MULTILINE).group(1)
    tree = output_of("cargo", "tree", "--locked", "--target", system, "--edges", "normal,no-proc-macro",
        "--prefix", "none", "--format", "{p}").splitlines()[1:]
    return sorted({" ".join(LINKED_CRATE.match(line).groups()) for line in tree})


# The names of the list that no line of the text starts with, in any letter case. The name of a font or picture may be
# that of a file in the folder that a line names.
def missing(names, text):
    lines = [line.lower() for line in text.splitlines() if " (" in line]
    titles = [line.split(" (")[0] for line in lines]
    return [name for name in names if not any(name.lower() == title or name.lower().startswith(f"{title}/")
        or title.startswith(f"{name.lower()} ") for title in titles)]


def main(app, given=None):
    project, page, folders = APPS[app]
    text = Path(given or page / NOTICES).read_text(encoding="utf-8")
    shipped = {"fonts and pictures": assets(page), "NuGet packages": packages(project),
        "npm packages": modules(folders), "parts of Rust and .NET": PARTS[app]}

    if app == "desktop":
        shipped["crates"] = crates()

    for kind, names in shipped.items():
        if not names:
            fail(f"The check found none of the {kind} that the {app} app ships.")

        print(f"The {app} app ships {len(names)} {kind}.")

    licenses = [path.relative_to(page).as_posix() for path in page.rglob("*") if "license" in path.name.lower()]
    exit_if_any([report_any(missing(names, text), f"{kind} without a notice in {NOTICES} of the {app} app")
        for kind, names in shipped.items()] + [report_any(licenses, f"license files of their own in the {app} app")])
    size = len(text.encode())
    print(f"{NOTICES} of the {app} app names them all. It has {size} bytes, {len(zlib.compress(text.encode()))} "
        "when compressed.")


if __name__ == "__main__":
    main(*sys.argv[1:])
