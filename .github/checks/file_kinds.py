# The kinds of tracked files and the projects, folders and files that several checks name.
RENDERER = "PalworldRandomizer.DomRenderer"
DESKTOP_HOST = "PalworldRandomizer.Desktop"
CHECKS = ".github/checks"
NATIVE_PART = f"{CHECKS}/real-app-tests/native"
NPM_LOCKFILE = f"{RENDERER}/package-lock.json"
LICENSE = "LICENSE"
CSHARP = (".cs",)
RUST = (".rs",)
PYTHON = (".py",)
JAVASCRIPT = (".js", ".mjs", ".cjs", ".jsx")
TYPESCRIPT = (".ts", ".mts", ".cts", ".tsx")

# The files in which the cases of several checks plant their faults.
MARKDOWN_FILE = "AGENTS.md"
JSON_FILE = "global.json"
CSHARP_FILE = f"{CHECKS}/csharp-rules/BlankLines.cs"
TYPESCRIPT_FILE = f"{RENDERER}/Lint/TypedRules.ts"


# Whether the path ends in one of the extensions, in any letter case.
def has_extension(path, extensions):
    return path.lower().endswith(extensions)
