# Usage: python -B .github/checks/notices.py <browser or desktop> [file], after the publish of that app. The desktop app
# needs Cargo too.
# Fails when the file Notices.txt, whose licenses and notices the Settings page of the app shows, or the file given in
# its place, leaves out something of others that the app ships:
# - a file in the folders Fonts and Pictures of the page, but for the icon of the app and the style sheets;
# - a NuGet package with a file for the app, as the list that NuGet made for the app and its system says;
# - an npm package with code in a script of the page, as the lists that the bundler wrote of its modules say;
# - in the desktop app a crate that Cargo links into the host, the standard library of Rust, the part of .NET that
#   starts the app's process, the Rust code in the package Blake3, and on Windows the part of WebView2 in a crate;
# - in the browser app .NET itself and the parts of its runtime that the notices of .NET leave out.
# Fails too when the page holds a license file of its own. Warns when the browser app ships another version of .NET than
# the one whose parts somebody looked through. Prints how large the file is, and how large when compressed.
import json
import re
import subprocess
import sys
import zlib
from pathlib import Path

from file_kinds import DESKTOP_HOST, NPM_LOCKFILE, RENDERER
from report import exit_if_any, fail, report_any
from text_files import ENCODING

NOTICES = "Assets/Notices.txt"
BUILD = Path(".build/Release")

# The project, the published page and the lists of the bundler for the scripts of each app.
APPS = {
    "browser": ("PalworldRandomizer.Browser", Path(".publish/Browser/wwwroot"), ("UIBundle.json",)),
    "desktop": ("PalworldRandomizer.AppProcess", BUILD / "PalworldRandomizer.AppProcess/obj/page",
        ("UIBundle.json", "HostBundle.json")),
}

# The runtime of .NET in the browser app, and its version when somebody last compared the parts below with it.
BROWSER_RUNTIME = "Microsoft.NETCore.App.Runtime.Mono.multithread.browser-wasm"
REVIEWED_RUNTIME = "11.0.1"

# The version of the NuGet package Blake3 that somebody last looked through, with the Rust code in its library on every
# system, and what that holds beside it outside Windows.
BLAKE3 = ["Blake3 2.2.1", "blake3 1.8.2", "constant_time_eq 0.3.1", "arrayref 0.3.9", "arrayvec 0.7.6",
    "crossbeam-deque 0.8.6", "crossbeam-epoch 0.9.18", "crossbeam-utils 0.8.21", "rayon-core 1.13.0", "libc 0.2.178",
    "cfg-if 1.0.1", "cfg-if 1.0.4", "rustc-demangle 0.1.26", "hashbrown 0.15.5", "Rust 1.92.0 standard library"]
UNIX_BLAKE3 = ["libc 0.2.177", "addr2line 0.25.0", "gimli 0.32.0", "object 0.37.3", "memchr 2.7.5", "adler2 2.0.1",
    "miniz_oxide 0.8.9"]
OF_BLAKE3 = "parts of Blake3"

# The parts of Rust and .NET that each app ships beside its crates and packages, and what only the desktop app for
# Windows ships beside them.
PARTS = {
    "browser": [BROWSER_RUNTIME, "Emscripten", "musl", "compiler-rt",
        "libc++", "libc++abi", "libunwind", "dlmalloc", "NetBSD bsearch", "Boehm GC",
        "giconv of Mono", "JSIL", "wasm-feature-detect"],
    "desktop": ["Rust standard library", ".NET app host"],
}
WINDOWS_PARTS = ["WebView2 loader"]

# The kinds of files that a NuGet package can bring into an app, and the name of the empty file that stands for none.
PACKAGE_FILES = ("runtime", "native", "resource")
NO_FILE = "_._"

# The folders with fonts and pictures, the one file in them that is the project's own, in small letters, and the endings
# of the files that are no asset themselves: style sheets and the compressed copies that the publish makes.
ASSET_FOLDERS = ("Fonts", "Pictures")
OWN_ASSETS = {"pictures/icon.ico"}
OTHER_ENDINGS = {".css", ".br", ".gz"}

# The folder of the npm package from which a module comes, with the name of the package, and the name and the version of
# a crate.
PACKAGE_FOLDER = re.compile(r"(?:.*/)?node_modules/((?:@[^/]+/)?[^/]+)")
LINKED_CRATE = re.compile(r"^(\S+) v(\S+)")


# What the JSON file at the path holds.
def read_json(path):
    return json.loads(Path(path).read_text(encoding=ENCODING))


# The fonts and pictures of the page, by their paths in its folder Assets.
def assets(page):
    root = page / "Assets"
    paths = [path for folder in ASSET_FOLDERS for path in (root / folder).rglob("*") if path.is_file()]
    names = {path.relative_to(root).as_posix() for path in paths if path.suffix not in OTHER_ENDINGS}
    return sorted(name for name in names if name.lower() not in OWN_ASSETS)


# The NuGet packages with a file for the app of the project, each as its name and version. A target with a slash in its
# name is one for a single system.
def packages(project):
    targets = read_json(BUILD / project / "obj/project.assets.json")["targets"]
    return sorted({name.replace("/", " ") for target, libraries in targets.items() if "/" in target
        for name, library in libraries.items() if library["type"] == "package"
        and any(Path(file).name != NO_FILE for kind in PACKAGE_FILES for file in library.get(kind, {}))})


# The npm packages with code in the scripts that the lists of the bundler describe, as their names and versions.
def modules(lists):
    locked = read_json(NPM_LOCKFILE)["packages"]
    bundles = [read_json(BUILD / RENDERER / "obj" / name) for name in lists]
    shipped = {path for bundle in bundles for script in bundle["outputs"].values()
        for path, part in script["inputs"].items() if part["bytesInOutput"]}
    folders = {match.group(0): match.group(1) for match in map(PACKAGE_FOLDER.match, shipped) if match}
    return sorted(f"{name} {locked[folder]['version']}" for folder, name in folders.items())


# What the command prints in the folder of the desktop host.
def output_of(*command):
    return subprocess.run(command, cwd=DESKTOP_HOST, check=True, stdout=subprocess.PIPE, encoding=ENCODING).stdout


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


# What to do about the parts of Blake3 when the text names another version of the package than BLAKE3, or else None.
def advice_on_blake3(text):
    version = re.search(r"^Blake3 \S+(?= \()", text, re.MULTILINE)

    if version is None or version.group() == BLAKE3[0]:
        return None
    return (f"The desktop app now ships {version.group()}, and the parts fit {BLAKE3[0]}. Look through the library of "
        f"the new version, then change the parts of Blake3 in {APPS['desktop'][0]}.csproj and the lists BLAKE3 and "
        "UNIX_BLAKE3 in notices.py.")


# Prints a warning annotation when the text names another version of the browser app's runtime than the reviewed one.
def warn_of_new_runtime(text):
    version = re.search(rf"^{re.escape(BROWSER_RUNTIME)} (\S+) \(", text, re.IGNORECASE | re.MULTILINE).group(1)

    if version != REVIEWED_RUNTIME:
        print(f"::warning title=New .NET in the browser app::The browser app now ships .NET {version}, and the list of "
            f"the parts of its runtime fits .NET {REVIEWED_RUNTIME}. Compare the target ListRuntimeParts of "
            f"{APPS['browser'][0]}.csproj with the new runtime, then set REVIEWED_RUNTIME in notices.py.")


# Checks the notices of the app, in the given file or else in the one of its page, and exits with 1 when one is missing.
def main(app, given=None):
    project, page, lists = APPS[app]
    text = Path(given or page / NOTICES).read_text(encoding=ENCODING)
    shipped = {"fonts and pictures": assets(page), "NuGet packages": packages(project),
        "npm packages": modules(lists), "parts of Rust and .NET": PARTS[app]}

    if app == "desktop":
        shipped["crates"] = crates()
        shipped[OF_BLAKE3] = BLAKE3 + ([] if sys.platform == "win32" else UNIX_BLAKE3)

    if app == "desktop" and sys.platform == "win32":
        shipped["parts of WebView2"] = WINDOWS_PARTS

    for kind, names in shipped.items():
        if not names:
            fail(f"The check found none of the {kind} that the {app} app ships.")

        print(f"The {app} app ships {len(names)} {kind}.")

    licenses = [path.relative_to(page).as_posix() for path in page.rglob("*") if "license" in path.name.lower()]
    advice = {OF_BLAKE3: advice_on_blake3(text)}
    exit_if_any([report_any(missing(names, text), f"{kind} without a notice in {NOTICES} of the {app} app",
        advice.get(kind)) for kind, names in shipped.items()]
        + [report_any(licenses, f"license files of their own in the {app} app")])

    if app == "browser":
        warn_of_new_runtime(text)

    size = len(text.encode())
    print(f"{NOTICES} of the {app} app names them all. It has {size} bytes, {len(zlib.compress(text.encode()))} "
        "when compressed.")


if __name__ == "__main__":
    main(*sys.argv[1:])
