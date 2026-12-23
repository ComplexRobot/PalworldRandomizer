# Usage: python3 -B crates.py, in the checkout of the base branch in a job with a Mac.
# Hands the later steps the variable CRATES_SET, the folder of the store with the set that fits the checkout, and
# CRATES_KEY, its name.
#
# What Cargo compiled of the packages from other authors, kept between two pull requests on one Mac. Each set belongs to
# one version of Rust and one content of Cargo.toml and Cargo.lock, so that a changed lock file compiles anew.
import hashlib
import shutil
import subprocess
from pathlib import Path

import files

PROJECT = "PalworldRandomizer.Tauri"
TARGET = ".build/Release/PalworldRandomizer.AppProcess/obj/cargo"
MANIFESTS = ("Cargo.toml", "Cargo.lock")

# The package of the app itself, which every pull request compiles for itself.
OWN_PACKAGE = "palworld-randomizer"


# The folder of the store with the set that fits the checkout.
def place_of(checkout: Path, store: Path) -> Path:
    project = checkout / PROJECT
    version = subprocess.run(["rustc", "--version"], cwd=project, check=True, stdout=subprocess.PIPE).stdout
    contents = version + b"".join((project / name).read_bytes() for name in MANIFESTS)
    return store / hashlib.sha256(contents).hexdigest()


# Copies the set that fits the checkout into it, so that the kept one stays as it is.
def bring(checkout: Path, store: Path) -> None:
    kept = place_of(checkout, store)

    if kept.exists():
        files.copy(kept, checkout / TARGET)
    else:
        print("No compiled crates are kept for this Cargo.lock.", flush=True)


# Moves what Cargo compiled in the checkout into the store, unless it holds that set, without what belongs to the app
# itself.
def keep(checkout: Path, store: Path) -> None:
    target = checkout / TARGET
    kept = place_of(checkout, store)

    if kept.exists() or not target.exists():
        return

    cleaned = subprocess.run(["cargo", "clean", "--release", "--locked", "--package", OWN_PACKAGE, "--target-dir",
        str(target)], cwd=checkout / PROJECT)

    if cleaned.returncode == 0:
        store.mkdir(parents=True, exist_ok=True)
        shutil.move(target, kept)


if __name__ == "__main__":
    import os

    import context

    fitting = place_of(Path.cwd(), context.CRATES)

    with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as variables:
        variables.write(f"CRATES_SET={fitting}\nCRATES_KEY={fitting.name}\n")
