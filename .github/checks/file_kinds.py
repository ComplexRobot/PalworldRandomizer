# The kinds of tracked files and the projects and files that several checks name.
RENDERER = "PalworldRandomizer.DomRenderer"
DESKTOP_HOST = "PalworldRandomizer.Tauri"
NPM_LOCKFILE = f"{RENDERER}/package-lock.json"
CARGO_LOCKFILE = f"{DESKTOP_HOST}/Cargo.lock"
CSHARP = (".cs",)
RUST = (".rs",)
PYTHON = (".py",)
SHELL = (".sh",)
JAVASCRIPT = (".js", ".mjs", ".cjs")
TYPESCRIPT = (".ts", ".mts", ".cts", ".tsx")


# Whether the path ends in one of the extensions, in any letter case.
def has_extension(path, extensions):
    return path.lower().endswith(extensions)
