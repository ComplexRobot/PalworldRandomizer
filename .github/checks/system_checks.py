# Usage: python -B .github/checks/system_checks.py <Windows, Linux or macOS> <app, host, start, desktop, platform, built
# or generated-files>
# Runs the steps of the part that belong to the system, one after the other. Three parts test the desktop app on Windows
# and Linux, each in a job of its own of tests.yml: app publishes it and provides the app of the base branch, host lints
# the Rust code and asks the host the questions of host-questions, and start compares the start of both apps. On macOS,
# desktop holds the steps of all three and the tests of the real app, which are jobs of their own in tests.yml on the
# other systems. platform runs the tests of the shared Python code, on Windows and Linux in tests.yml. mac-tests.yml
# runs desktop and platform on macOS. built starts the desktop app from the folder of a build in Debug, as Visual Studio
# does, in the job build of tests.yml. generated-files runs the C# tests of the generated files on Windows, in a job of
# its own. They belong to desktop on macOS, and the job csharp-tests of tests.yml runs them on Linux. A step that needs
# the ones before it runs only while none failed, and every other step runs in any case. Prints each step's output in a
# group of its own, notes the start and the end of each in the file system-checks.txt of RUNNER_TEMP, a failed download
# as unavailable, and exits 1 when a step failed.
# BASH_PROGRAM is the Bash that runs the scripts, by default the first on the PATH, and DESKTOP_PYTHON the Python with
# the packages of the system, by default python3.
import os
import subprocess
import sys
import time
from dataclasses import dataclass, field, replace
from pathlib import Path
from string import Template

from file_kinds import CHECKS, DESKTOP_HOST
from report import fail, print_error
from step_notes import BASE_APP, NOTES_FILE, SUMMARY_FILE, Note, write_note
from text_files import ENCODING

WINDOWS = "Windows"
LINUX = "Linux"
MACOS = "macOS"
SYSTEMS = (WINDOWS, LINUX, MACOS)
APP = "app"
HOST = "host"
START = "start"
DESKTOP = "desktop"
PLATFORM = "platform"
BUILT = "built"
GENERATED_FILES = "generated-files"

PLATFORM_TESTS = f"{CHECKS}/platform-tests"
REAL_APP_TESTS = f"{CHECKS}/real-app-tests"
BUILD = Path(".build").resolve().as_posix()
RUST_TARGET = Path(__file__).with_name("CargoFolder.txt").read_text(encoding=ENCODING)

# The setting of Cargo that leaves the crate of the host unoptimized, to shorten its link step.
UNOPTIMIZED_HOST = Path(__file__).with_name("UnoptimizedHost.txt").read_text(encoding=ENCODING)

PUBLISH = "Publish"
UNOPTIMIZED_PUBLISH = "Publish with an unoptimized host"
ASKING_APP = "Build the app that asks its host"
NATIVE_PART = "Compile the native part of the tests of the real app"
READY_MAC = "Get the Mac ready for the tests of the real app"
PROVIDE_BASE = "Provide the app to compare the start with"
BASH = os.environ.get("BASH_PROGRAM", "bash")
PYTHON = os.environ.get("DESKTOP_PYTHON", "python3")

# The window manager of linux_session.sh, under which the app asks its host and its start is compared.
XFWM4 = "xfwm4"

# Turns the lint of the TypeScript files off, because the job typescript-lint of tests.yml lints them.
NO_LINT = {"LintScripts": "false"}

# The classes of C# tests of the generated files, whose result depends on the system, because each system has its own
# rules for file names.
GENERATED_FILE_TESTS = ("GeneratedFileTests", "FileNameDateTests")

# The files of RUNNER_TEMP that note the steps and take the variables that a step hands to the later ones through
# GITHUB_ENV.
NOTES = Path(os.environ["RUNNER_TEMP"], NOTES_FILE)
VARIABLES = Path(os.environ["RUNNER_TEMP"], "system-checks-variables.txt")

# The file for the summary of the run where GitHub gives none, as on the shared Mac.
SUMMARY = Path(os.environ["RUNNER_TEMP"], SUMMARY_FILE)


# One step: its name, its command, the part and the systems to which it belongs, whether it needs that no step before it
# failed or that a certain one passed, whether it only downloads, the window manager of the desktop session in which it
# runs on Linux, the folder in which it runs, the variables that it gets and the minutes after which it ends and fails.
# An argument may name a variable of an earlier step as ${NAME}.
@dataclass(frozen=True)
class Step:
    name: str
    command: list[str]
    part: str = DESKTOP
    systems: tuple[str, ...] = SYSTEMS
    needs_all: bool = False
    needs: str | None = None
    is_download: bool = False
    session: str | None = None
    folder: str = "."
    environment: dict[str, str] = field(default_factory=dict)
    minutes: float | None = None


# The steps in the part, for which tests.yml has a job of its own on Windows and Linux. One Mac runs all of them, so on
# macOS they stay in DESKTOP.
def in_part(part: str, system: str, chosen: list[Step]) -> list[Step]:
    return chosen if system == MACOS else [replace(step, part=part) for step in chosen]


# The steps that publish the app for the system with the given name and check its licenses.
def publish_steps(system: str) -> list[Step]:
    return [
        Step(PUBLISH, [BASH, f"{CHECKS}/desktop_publish.sh", system], needs_all=True, environment=NO_LINT),
        Step("Licenses of everything in the desktop app",
            [PYTHON, "-B", f"{CHECKS}/notices.py", DESKTOP], needs_all=True),
    ]


# The steps that publish the app with a host that Cargo does not optimize, which differs in nothing else, and that run
# the cases of the check of the licenses on it. On macOS, the published app stands in for it.
def unoptimized_steps(system: str) -> list[Step]:
    return [
        Step(UNOPTIMIZED_PUBLISH, ["dotnet", "publish", "PalworldRandomizer.Desktop", f"-p:PublishProfile={system}",
            f"-p:CargoOptions=--release --locked --config {UNOPTIMIZED_HOST}"], systems=(WINDOWS, LINUX),
            environment=NO_LINT),
        Step("Licenses of everything in the desktop app, failing cases",
            [BASH, f"{CHECKS}/notices_cases.sh", DESKTOP, PYTHON], systems=(LINUX,), needs_all=True),
    ]


# The steps that check the Rust code of the app, with the variable of the Python packages.
def rust_steps(packages: dict[str, str]) -> list[Step]:
    return [
        Step("Rust lint", ["cargo", "clippy", "--release", "--locked", "--target-dir", f"../{RUST_TARGET}"],
            needs_all=True, folder=DESKTOP_HOST),
        Step("Unused private Rust names",
            [PYTHON, "-B", f"{CHECKS}/rust_unused.py", DESKTOP_HOST, RUST_TARGET], needs_all=True,
            environment=packages),
    ]


# The step with the name that releases what a test left pressed on a Mac and empties the clipboard. It runs whatever
# became of the other steps. clean_mac.py does neither, and a test that was killed cannot.
def release_step(name: str) -> Step:
    return Step(name, [BASH, f"{REAL_APP_TESTS}/mac_release.sh"], systems=(MACOS,))


# The step that provides the app of the base branch for the system with the given name.
def base_step(system: str) -> Step:
    return Step(PROVIDE_BASE, [BASH, f"{CHECKS}/desktop_publish_base.sh", system, ".build/base", BASE_APP],
        needs_all=True, environment=NO_LINT)


# The steps that get a Mac ready for the steps that start the app in the folder.
def ready_mac_steps(app_folder: str, native_part: str) -> list[Step]:
    return [
        release_step("Release each key and mouse button and empty the clipboard"),
        Step(NATIVE_PART, [BASH, f"{REAL_APP_TESTS}/native_part.sh", native_part], systems=(MACOS,), needs=PUBLISH),
        Step(READY_MAC, [BASH, f"{REAL_APP_TESTS}/tools.sh", native_part], systems=(MACOS,), needs=NATIVE_PART,
            minutes=5),
        Step("First start of the app on the Mac", [BASH, f"{REAL_APP_TESTS}/mac_first_start.sh", app_folder],
            systems=(MACOS,), needs=READY_MAC),
    ]


# The steps that test the app in the folder on a Mac, with the variable of the folder of .NET.
def mac_app_steps(app_folder: str, native_part: str, runtime: dict[str, str]) -> list[Step]:
    return [
        Step("Tests of the real app", ["node", f"{REAL_APP_TESTS}/RunMac.ts", app_folder, native_part],
            systems=(MACOS,), needs=READY_MAC, environment=runtime, minutes=5),
        release_step("Release what the tests left pressed and empty the clipboard"),
    ]


# The steps that ask the host of the app and the made-up host of the interface tests the same questions, after the step
# with the name that published the app, with the variable of the folder of .NET.
def question_steps(publish: str, runtime: dict[str, str]) -> list[Step]:
    questions = f"{CHECKS}/host-questions"
    return [
        Step(ASKING_APP, ["node", f"{questions}/BuildAskingApp.ts"], needs=publish, minutes=10),
        Step("Host questions", ["node", f"{questions}/RunQuestions.ts", DESKTOP, PYTHON], needs=ASKING_APP,
            session=XFWM4, environment=runtime, minutes=10),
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
            session=XFWM4, environment={**speed, **runtime}),
    ]


# The steps that start the app from the folder of a build, with the variable of the Python packages.
def built_steps(packages: dict[str, str]) -> list[Step]:
    return [
        Step("Install psutil from PyPI",
            [PYTHON, "-m", "pip", "install", "--target", packages["PYTHONPATH"], "--constraint",
            f"{CHECKS}/PythonPackages.txt", "psutil"], BUILT, systems=(WINDOWS,), is_download=True),
        Step("Start and end of the app that the build made", [PYTHON, "-B", f"{PLATFORM_TESTS}/live_built_app.py"],
            BUILT, systems=(WINDOWS,), environment={**packages,
            "DESKTOP_APP": ".build/Debug/PalworldRandomizer.Desktop/PalworldRandomizer.AppProcess.exe"}),
    ]


# The steps that run GENERATED_FILE_TESTS on Windows and macOS. Each class has a step of its own, which fails when its
# filter matches no test.
def generated_file_steps() -> list[Step]:
    return [Step(f"C# tests {tests}",
        ["dotnet", "test", f"{CHECKS}/csharp-tests/CSharpTests.csproj", "-p:WithHost=false", "--filter",
        f"FullyQualifiedName~.{tests}.", "--", "RunConfiguration.TreatNoTestsAsError=true"], part, systems=(system,))
        for part, system in ((GENERATED_FILES, WINDOWS), (DESKTOP, MACOS)) for tests in GENERATED_FILE_TESTS]


# The steps of the part platform.
def platform_steps() -> list[Step]:
    return [Step("Tests of the shared Python code", [BASH, f"{CHECKS}/platform_tests.sh"], PLATFORM)]


# The steps of all systems in their order, for the system with the given name.
def steps(system: str) -> list[Step]:
    app_folder = f".publish/{system}"
    app = f"{app_folder}/PalworldRandomizer{'.exe' if system == WINDOWS else ''}"
    native_part = ".build/real-app"
    packages = {"PYTHONPATH": f"{BUILD}/python-packages"}
    # The folder in which the app finds .NET on a Mac of GitHub.
    runtime = {"DOTNET_ROOT": str(Path.home() / ".dotnet")} if system == MACOS else {}
    return [
        # tests.yml installs them before the parts that need them.
        Step("Install SciPy, psutil and Tree-sitter from PyPI",
            [BASH, f"{CHECKS}/desktop_packages.sh", PYTHON], systems=(MACOS,), needs_all=True, is_download=True,
            environment={"PIP_VENV": f"{BUILD}/pip", "PACKAGES": packages["PYTHONPATH"]}),
        *in_part(APP, system, publish_steps(system)),
        *in_part(HOST, system, unoptimized_steps(system)),
        *in_part(HOST, system, rust_steps(packages)),
        *in_part(APP, system, [base_step(system)]),
        *ready_mac_steps(app_folder, native_part),
        *in_part(HOST, system, question_steps(PUBLISH if system == MACOS else UNOPTIMIZED_PUBLISH, runtime)),
        *mac_app_steps(app_folder, native_part, runtime),
        # The part start gets the app of the base branch from the job that ran the part app.
        *([] if system == MACOS else in_part(START, system, [base_step(system)])),
        *in_part(START, system, speed_steps(app, packages, runtime)),
        *built_steps(packages),
        *generated_file_steps(),
        *platform_steps(),
    ]


# Runs the step and returns its exit code, after the desktop session's when it runs in one.
def run(step: Step, system: str) -> int:
    session = []

    if step.session is not None and system == LINUX:
        session = [BASH, f"{PLATFORM_TESTS}/linux_session.sh", step.session]

    environment = {"GITHUB_STEP_SUMMARY": str(SUMMARY), **os.environ, "GITHUB_ENV": str(VARIABLES),
        **handed_variables(), **step.environment}
    command = [Template(argument).safe_substitute(environment) for argument in (*session, *step.command)]

    try:
        return subprocess.run(command, cwd=step.folder, env=environment,
            timeout=None if step.minutes is None else step.minutes * 60).returncode
    except subprocess.TimeoutExpired:
        print(f"{step.name} did not end within {step.minutes} minutes.", flush=True)
        return 1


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
