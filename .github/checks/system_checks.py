# Usage: python -B .github/checks/system_checks.py <Windows, Linux or macOS> <desktop or platform>
# Runs the steps of the part that belong to the system, one after the other: desktop publishes and lints the desktop
# app, drives it and compares its start with that of the base commit, and platform runs the driver contract tests, the
# shared case tests, the check of the browser publication in .publish/Browser and on macOS the shared cases on it in
# Safari. tests.yml runs both parts on Windows and Linux, and mac-tests.yml on macOS. A step that needs the ones before
# it runs only while none failed, and every other step runs in any case. Prints each step's output in a group of its
# own, notes the start and the end of each in the file system-checks.txt of RUNNER_TEMP, a failed download as
# unavailable, and exits 1 when a step failed.
# BASH_PROGRAM is the Bash that runs the scripts, by default the first on the PATH, DESKTOP_PYTHON the Python with the
# packages of the system, by default python3, and WINDOW_MANAGER the one of linux_session.sh in which the app runs. Of
# the two on Linux, mutter leaves out the steps that need no second window manager.
import os
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from string import Template

from file_kinds import DESKTOP_HOST
from report import fail, print_error
from text_files import ENCODING

WINDOWS = "Windows"
LINUX = "Linux"
MACOS = "macOS"
SYSTEMS = (WINDOWS, LINUX, MACOS)
DESKTOP = "desktop"
PLATFORM = "platform"

CHECKS = ".github/checks"
PLATFORM_TESTS = f"{CHECKS}/platform-tests"
BUILD = Path(".build").resolve().as_posix()
RUST_TARGET = ".build/Release/PalworldRandomizer.AppProcess/obj/cargo"
PUBLISH = "Publish"
PROVIDE_BASE = "Provide the app of the base commit"
CHECK_PUBLICATION = "Check the browser publication"
BASH = os.environ.get("BASH_PROGRAM", "bash")
PYTHON = os.environ.get("DESKTOP_PYTHON", "python3")
WINDOW_MANAGER = "WINDOW_MANAGER"
MUTTER = "mutter"

# The files of RUNNER_TEMP that note the steps and take the variables that a step hands to the later ones through
# GITHUB_ENV.
NOTES = Path(os.environ["RUNNER_TEMP"], "system-checks.txt")
VARIABLES = Path(os.environ["RUNNER_TEMP"], "system-checks-variables.txt")

# The folder whose pictures the job with a Mac uploads.
PICTURES = str(Path(os.environ["RUNNER_TEMP"], "case-screenshots"))


# One step: its name, its command, the part and the systems to which it belongs, whether it needs that no step before it
# failed, or that a certain one passed, whether it only downloads, whether it runs in the desktop session of Linux,
# whether the run under Mutter leaves it to the one under the other window manager, the folder in which it runs and the
# variables that it gets. An argument may name a variable of an earlier step as ${NAME}.
@dataclass(frozen=True)
class Step:
    name: str
    command: list[str]
    part: str = DESKTOP
    systems: tuple[str, ...] = SYSTEMS
    needs_all: bool = False
    needs: str | None = None
    is_download: bool = False
    in_session: bool = False
    not_under_mutter: bool = False
    folder: str = "."
    environment: dict[str, str] = field(default_factory=dict)


# The steps of all systems in their order, for the system with the given name.
def steps(system: str) -> list[Step]:
    app = f".publish/Tauri/{system}/PalworldRandomizer{'.exe' if system == WINDOWS else ''}"
    packages = {"PYTHONPATH": f"{BUILD}/python-packages"}
    driver = {**packages, "DESKTOP_APP": app}
    speed = {"PYTHONPATH": os.pathsep.join([packages["PYTHONPATH"], PLATFORM_TESTS])}
    # The folder in which the app finds .NET on a Mac of GitHub.
    runtime = {"DOTNET_ROOT": str(Path.home() / ".dotnet")} if system == MACOS else {}
    return [
        Step("Install SciPy, psutil and Tree-sitter, on Linux PyGObject and on macOS Pillow, from PyPI",
            [BASH, f"{CHECKS}/desktop_packages.sh", PYTHON], needs_all=True, is_download=True,
            environment={"PIP_VENV": f"{BUILD}/pip", "PACKAGES": packages["PYTHONPATH"]}),
        Step(PUBLISH, [BASH, f"{CHECKS}/desktop_publish.sh", system], needs_all=True),
        Step("Licenses of everything in the desktop app",
            [PYTHON, "-B", f"{CHECKS}/notices.py", DESKTOP], needs_all=True),
        Step("Licenses of everything in the desktop app, failing cases",
            [BASH, f"{CHECKS}/notices_cases.sh", DESKTOP, PYTHON], systems=(LINUX,), needs_all=True),
        Step("Rust lint", ["cargo", "clippy", "--release", "--locked", "--target-dir", f"../{RUST_TARGET}"],
            needs_all=True, folder=DESKTOP_HOST),
        Step("Unused private Rust names",
            [PYTHON, "-B", f"{CHECKS}/rust_unused.py", DESKTOP_HOST, RUST_TARGET], needs_all=True,
            environment=packages),
        Step("Unused private Rust names passing and failing cases", [BASH, f"{CHECKS}/rust_unused_cases.sh", PYTHON],
            systems=(LINUX,), environment=packages),
        Step(PROVIDE_BASE, [BASH, f"{CHECKS}/desktop_publish_base.sh", system, ".build/base", ".build/base-app"],
            needs_all=True, not_under_mutter=True),
        Step("Dismiss the Local Network alert",
            [PYTHON, "-B", "-W", "error", f"{PLATFORM_TESTS}/mac_network_alert.py"], systems=(MACOS,), needs_all=True),
        Step("Small icons in the Dock", [PYTHON, "-B", "-W", "error", f"{PLATFORM_TESTS}/mac_dock.py"],
            systems=(MACOS,)),
        Step("Desktop driver steps", [PYTHON, "-B", f"{PLATFORM_TESTS}/live_desktop.py"], in_session=True,
            environment={**driver, **runtime}),
        Step("Desktop page policy", [PYTHON, "-B", f"{PLATFORM_TESTS}/live_page_policy.py"], needs=PUBLISH,
            in_session=True, not_under_mutter=True, environment={**packages, **runtime}),
        Step("Desktop error steps", [PYTHON, "-B", f"{PLATFORM_TESTS}/live_errors.py"], in_session=True,
            environment={**driver, **runtime}),
        Step("Desktop recovery steps", [PYTHON, "-B", f"{PLATFORM_TESTS}/live_recovery.py"],
            in_session=True, not_under_mutter=True, environment={**driver, **runtime}),
        Step("Desktop start speed decision tests", [PYTHON, "-B", f"{CHECKS}/desktop_speed_cases.py"],
            not_under_mutter=True, environment=speed),
        Step("Desktop start speed against the base commit",
            [PYTHON, "-B", f"{CHECKS}/desktop_speed.py", "${BASE_APP}", app], needs=PROVIDE_BASE, in_session=True,
            not_under_mutter=True, environment={**speed, **runtime}),
        Step("Driver contract and shared case tests", [BASH, f"{CHECKS}/platform_tests.sh"], PLATFORM),
        Step(CHECK_PUBLICATION, [BASH, f"{CHECKS}/browser_publication.sh", "verify"], PLATFORM),
        Step("Shared cases in Safari",
            [PYTHON, "-B", "-u", "-W", "error", f"{PLATFORM_TESTS}/browser_cases.py", "Safari", PICTURES],
            PLATFORM, systems=(MACOS,), needs=CHECK_PUBLICATION, environment=packages),
    ]


# Runs the step and returns its exit code, after the desktop session's when it runs in one.
def run(step: Step, system: str) -> int:
    session = []

    if step.in_session and system == LINUX:
        session = [BASH, f"{PLATFORM_TESTS}/linux_session.sh", os.environ[WINDOW_MANAGER]]

    environment = {**os.environ, "GITHUB_ENV": str(VARIABLES), **handed_variables(), **step.environment}
    command = [Template(argument).safe_substitute(environment) for argument in (*session, *step.command)]
    return subprocess.run(command, cwd=step.folder, env=environment).returncode


# The variables that earlier steps wrote to VARIABLES, each on a line of its own.
def handed_variables() -> dict[str, str]:
    lines = VARIABLES.read_text(encoding=ENCODING).splitlines() if VARIABLES.exists() else []
    return dict(line.split("=", 1) for line in lines)


# Runs the steps of the part on the system, and returns the names of those that failed.
def run_part(system: str, part: str, notes) -> list[str]:
    passed = []
    failed = []

    for step in steps(system):
        if step.part != part or system not in step.systems:
            continue

        if step.not_under_mutter and os.environ.get(WINDOW_MANAGER) == MUTTER:
            print(f"{step.name}: left to the run under the other window manager.", flush=True)
            continue

        if (step.needs_all and failed) or (step.needs is not None and step.needs not in passed):
            print(f"{step.name}: left out, because a step before it failed.", flush=True)
            continue

        print(f"started\t{step.name}", file=notes, flush=True)
        print(f"::group::{step.name}", flush=True)
        started = time.monotonic()
        exit_code = run(step, system)
        print("::endgroup::", flush=True)
        word = "failed" if exit_code else "passed"
        (failed if exit_code else passed).append(step.name)
        print(f"{'unavailable' if exit_code and step.is_download else word}\t{step.name}", file=notes, flush=True)
        print(f"{step.name}: {word} after {time.monotonic() - started:.0f} s.", flush=True)

        if exit_code:
            print_error(f"{step.name} failed with exit code {exit_code}.")

    return failed


# Runs the part on the system, and exits 1 when a step failed or none belongs to them.
def main(system: str, part: str) -> None:
    if not any(step.part == part and system in step.systems for step in steps(system)):
        fail(f"No step belongs to the part {part} on {system}.")

    with open(NOTES, "a", encoding=ENCODING) as notes:
        failed = run_part(system, part, notes)

    print(f"Failed: {', '.join(failed)}" if failed else f"Every step of the part {part} passed on {system}.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main(*sys.argv[1:])
