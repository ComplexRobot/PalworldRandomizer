# Usage: python -B .github/checks/system_checks.py <Windows, Linux or macOS> <desktop, platform or built>
# Runs the steps of the part that belong to the system, one after the other: desktop publishes and lints the desktop
# app, drives it, on Linux under both window managers, and compares its start with that of an app of the base branch,
# and platform runs the driver contract tests, the shared case tests and on macOS the shared cases on the browser
# publication in .publish/Browser in Safari. tests.yml runs both parts on Windows and Linux, and mac-tests.yml on macOS.
# built starts the desktop app from the folder of a build in Debug, as Visual Studio does, in the job build of
# tests.yml. The C# tests of the generated files belong to built on Windows and to desktop on macOS, and the job
# csharp-tests of tests.yml runs them on Linux. A step that needs the ones before it runs only while none failed, one
# that needs a change of the app runs only after such a change, and every other step runs in any case. Prints each
# step's output in a group of its own, notes the start and the end of each in the file system-checks.txt of
# RUNNER_TEMP, a failed download as unavailable, and exits 1 when a step failed.
# BROWSER_CHECKOUT is the checkout with the browser publication and the shared cases that run on it in Safari, by
# default the working folder. BASH_PROGRAM is the Bash that runs the scripts, by default the first on the PATH, and
# DESKTOP_PYTHON the Python with the packages of the system, by default python3.
import os
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from string import Template

from app_changes import CHECKS, changes_app
from file_kinds import DESKTOP_HOST
from report import fail, print_error
from step_notes import APP_STATE, BASE_APP, BROWSER_CHECKOUT, NOTES_FILE, SCREENSHOTS_FOLDER, Note, write_note
from text_files import ENCODING

WINDOWS = "Windows"
LINUX = "Linux"
MACOS = "macOS"
SYSTEMS = (WINDOWS, LINUX, MACOS)
DESKTOP = "desktop"
PLATFORM = "platform"
BUILT = "built"

PLATFORM_TESTS = f"{CHECKS}/platform-tests"
BUILD = Path(".build").resolve().as_posix()
RUST_TARGET = Path(__file__).with_name("CargoFolder.txt").read_text(encoding=ENCODING)
PUBLISH = "Publish"
PROVIDE_BASE = "Provide the app to compare the start with"
BASH = os.environ.get("BASH_PROGRAM", "bash")
PYTHON = os.environ.get("DESKTOP_PYTHON", "python3")

# The window managers of linux_session.sh.
XFWM4 = "xfwm4"
MUTTER = "mutter"

# The files of live_desktop.py that run under xfwm4 alone, because no window manager changes what they test.
SAME_UNDER_MUTTER = ("live_dotnet", "live_game_data", "live_program", "live_settings", "live_setup")

# Turns the lint of the TypeScript files off, because the job build of tests.yml lints them for the whole run.
NO_LINT = {"LintScripts": "false"}

# The classes of C# tests whose result depends on the system, because each system has its own rules for file names.
FILE_NAME_TESTS = ("GeneratedFileTests", "FileNameDateTests")

# The files of RUNNER_TEMP that note the steps and take the variables that a step hands to the later ones through
# GITHUB_ENV.
NOTES = Path(os.environ["RUNNER_TEMP"], NOTES_FILE)
VARIABLES = Path(os.environ["RUNNER_TEMP"], "system-checks-variables.txt")

# The folder whose screenshots the job with a Mac uploads.
SCREENSHOTS = str(Path(os.environ["RUNNER_TEMP"], SCREENSHOTS_FOLDER))


# One step: its name, its command, the part and the systems to which it belongs, whether it needs that no step before it
# failed, that a certain one passed or that the pull request changes the app, whether it only downloads, the window
# manager of the desktop session in which it runs on Linux, the folder in which it runs and the variables that it gets.
# An argument may name a variable of an earlier step as ${NAME}.
@dataclass(frozen=True)
class Step:
    name: str
    command: list[str]
    part: str = DESKTOP
    systems: tuple[str, ...] = SYSTEMS
    needs_all: bool = False
    needs: str | None = None
    needs_app_change: bool = False
    is_download: bool = False
    session: str | None = None
    folder: str = "."
    environment: dict[str, str] = field(default_factory=dict)


# The steps that publish the app for the system with the given name and check its licenses, and the cases of that check.
def publish_steps(system: str) -> list[Step]:
    return [
        Step(PUBLISH, [BASH, f"{CHECKS}/desktop_publish.sh", system], needs_all=True, environment=NO_LINT),
        Step("Licenses of everything in the desktop app",
            [PYTHON, "-B", f"{CHECKS}/notices.py", DESKTOP], needs_all=True),
        Step("Licenses of everything in the desktop app, failing cases",
            [BASH, f"{CHECKS}/notices_cases.sh", DESKTOP, PYTHON], systems=(LINUX,), needs_all=True),
    ]


# The steps that check the Rust code of the app, and the cases of one of these checks, with the variable of the Python
# packages.
def rust_steps(packages: dict[str, str]) -> list[Step]:
    return [
        Step("Rust lint", ["cargo", "clippy", "--release", "--locked", "--target-dir", f"../{RUST_TARGET}"],
            needs_all=True, folder=DESKTOP_HOST),
        Step("Unused private Rust names",
            [PYTHON, "-B", f"{CHECKS}/rust_unused.py", DESKTOP_HOST, RUST_TARGET], needs_all=True,
            environment=packages),
        Step("Unused private Rust names passing and failing cases", [BASH, f"{CHECKS}/rust_unused_cases.sh", PYTHON],
            systems=(LINUX,), environment=packages),
    ]


# The steps that prepare the desktop of a Mac for the steps that drive the app.
def mac_desktop_steps() -> list[Step]:
    return [
        Step("Dismiss the Local Network alert",
            [PYTHON, "-B", "-W", "error", f"{PLATFORM_TESTS}/mac_network_alert.py"], systems=(MACOS,), needs_all=True),
        Step("Small icons in the Dock", [PYTHON, "-B", "-W", "error", f"{PLATFORM_TESTS}/mac_dock.py"],
            systems=(MACOS,)),
        Step("Release each key and mouse button",
            [PYTHON, "-B", "-W", "error", f"{PLATFORM_TESTS}/mac_held_input.py"], systems=(MACOS,)),
    ]


# The steps that drive the published app, on Linux under the first window manager, with the variables of the driver, of
# the Python packages and of the folder of .NET.
def live_steps(driver: dict[str, str], packages: dict[str, str], runtime: dict[str, str]) -> list[Step]:
    return [
        Step("Desktop driver steps", [PYTHON, "-B", f"{PLATFORM_TESTS}/live_desktop.py"], session=XFWM4,
            environment={**driver, **runtime}),
        Step("Desktop page policy", [PYTHON, "-B", f"{PLATFORM_TESTS}/live_page_policy.py"], needs=PUBLISH,
            session=XFWM4, environment={**packages, **runtime}),
        Step("Desktop error steps", [PYTHON, "-B", f"{PLATFORM_TESTS}/live_errors.py"], session=XFWM4,
            environment={**driver, **runtime}),
        Step("Desktop recovery steps", [PYTHON, "-B", f"{PLATFORM_TESTS}/live_recovery.py"], session=XFWM4,
            environment={**driver, **runtime}),
    ]


# The steps that compare the start of the app at the path with that of an app of the base branch, and those that test
# this comparison, with the variables of the Python packages and of the folder of .NET.
def speed_steps(app: str, packages: dict[str, str], runtime: dict[str, str]) -> list[Step]:
    speed = {"PYTHONPATH": os.pathsep.join([packages["PYTHONPATH"], PLATFORM_TESTS])}
    return [
        Step("Desktop start speed decision tests", [PYTHON, "-B", f"{CHECKS}/desktop_speed_cases.py"],
            environment=speed),
        Step("Choice of the app to compare with, passing and failing cases",
            [BASH, f"{CHECKS}/base_app_download_cases.sh"], systems=(LINUX,)),
        Step("Desktop start speed against the base branch",
            [PYTHON, "-B", f"{CHECKS}/desktop_speed.py", "${BASE_APP}", "${BASE_COMMIT}", app], needs=PROVIDE_BASE,
            needs_app_change=True, session=XFWM4, environment={**speed, **runtime}),
    ]


# The steps that drive the app on Linux under the second window manager, with the variables of the driver.
def mutter_steps(driver: dict[str, str]) -> list[Step]:
    return [
        Step("Desktop driver steps under Mutter",
            [PYTHON, "-B", f"{PLATFORM_TESTS}/live_desktop.py", *SAME_UNDER_MUTTER], systems=(LINUX,), session=MUTTER,
            environment=driver),
        Step("Desktop error steps under Mutter", [PYTHON, "-B", f"{PLATFORM_TESTS}/live_errors.py"],
            systems=(LINUX,), session=MUTTER, environment=driver),
    ]


# The steps that start the app from the folder of a build, with the variable of the Python packages.
def built_steps(packages: dict[str, str]) -> list[Step]:
    return [
        Step("Install psutil and comtypes from PyPI",
            [PYTHON, "-m", "pip", "install", "--target", packages["PYTHONPATH"], "--constraint",
            f"{CHECKS}/PythonPackages.txt", "psutil", "comtypes"], BUILT, systems=(WINDOWS,), is_download=True),
        Step("Start and end of the app that the build made", [PYTHON, "-B", f"{PLATFORM_TESTS}/live_built_app.py"],
            BUILT, systems=(WINDOWS,), environment={**packages,
            "DESKTOP_APP": ".build/Debug/PalworldRandomizer.Desktop/PalworldRandomizer.AppProcess.exe"}),
    ]


# The steps that run FILE_NAME_TESTS on Windows and macOS. Each class has a step of its own, which fails when its filter
# matches no test.
def file_name_steps() -> list[Step]:
    return [Step(f"C# tests {tests}",
        ["dotnet", "test", f"{CHECKS}/csharp-tests/CSharpTests.csproj", "-p:WithHost=false", "--filter",
        f"FullyQualifiedName~.{tests}.", "--", "RunConfiguration.TreatNoTestsAsError=true"], part, systems=(system,))
        for part, system in ((BUILT, WINDOWS), (DESKTOP, MACOS)) for tests in FILE_NAME_TESTS]


# The steps of the part platform, with the variable of the Python packages.
def platform_steps(packages: dict[str, str]) -> list[Step]:
    return [
        Step("Install comtypes for the Windows driver from PyPI",
            [PYTHON, "-m", "pip", "install", "--target", packages["PYTHONPATH"], "--constraint",
            f"{CHECKS}/PythonPackages.txt", "comtypes"], PLATFORM, systems=(WINDOWS,), is_download=True),
        Step("Driver contract and shared case tests", [BASH, f"{CHECKS}/platform_tests.sh"], PLATFORM,
            environment=packages),
        Step("Shared cases in Safari",
            [PYTHON, "-B", "-u", "-W", "error", f"{PLATFORM_TESTS}/browser_cases.py", "Safari", SCREENSHOTS],
            PLATFORM, systems=(MACOS,), folder=os.environ.get(BROWSER_CHECKOUT, "."), environment=packages),
    ]


# The steps of all systems in their order, for the system with the given name.
def steps(system: str) -> list[Step]:
    app = f".publish/{system}/PalworldRandomizer{'.exe' if system == WINDOWS else ''}"
    packages = {"PYTHONPATH": f"{BUILD}/python-packages"}
    driver = {**packages, "DESKTOP_APP": app, "APP_STATE": APP_STATE}
    # The folder in which the app finds .NET on a Mac of GitHub.
    runtime = {"DOTNET_ROOT": str(Path.home() / ".dotnet")} if system == MACOS else {}
    return [
        Step("Install SciPy, psutil, Tree-sitter, Pillow, and PyGObject on Linux or comtypes on Windows, from PyPI",
            [BASH, f"{CHECKS}/desktop_packages.sh", PYTHON], needs_all=True, is_download=True,
            environment={"PIP_VENV": f"{BUILD}/pip", "PACKAGES": packages["PYTHONPATH"]}),
        *publish_steps(system),
        *rust_steps(packages),
        Step(PROVIDE_BASE, [BASH, f"{CHECKS}/desktop_publish_base.sh", system, ".build/base", BASE_APP],
            needs_all=True, needs_app_change=True, environment=NO_LINT),
        *mac_desktop_steps(),
        *live_steps(driver, packages, runtime),
        *speed_steps(app, packages, runtime),
        *mutter_steps(driver),
        *built_steps(packages),
        *file_name_steps(),
        *platform_steps(packages),
    ]


# Runs the step and returns its exit code, after the desktop session's when it runs in one.
def run(step: Step, system: str) -> int:
    session = []

    if step.session is not None and system == LINUX:
        session = [BASH, f"{PLATFORM_TESTS}/linux_session.sh", step.session]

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

        if step.needs_app_change and not changes_app(DESKTOP):
            print(f"{step.name}: left out, because the pull request changes nothing in the app.", flush=True)
            continue

        if (step.needs_all and failed) or (step.needs is not None and step.needs not in passed):
            print(f"{step.name}: left out, because a step before it failed.", flush=True)
            continue

        write_note(notes, Note.STARTED, step.name)
        print(f"::group::{step.name}", flush=True)
        started = time.monotonic()
        exit_code = run(step, system)
        print("::endgroup::", flush=True)
        result = Note.FAILED if exit_code else Note.PASSED
        (failed if exit_code else passed).append(step.name)
        write_note(notes, Note.UNAVAILABLE if exit_code and step.is_download else result, step.name)
        print(f"{step.name}: {result.value} after {time.monotonic() - started:.0f} s.", flush=True)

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
