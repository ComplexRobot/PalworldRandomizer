# Usage: python -B .github/checks/system_checks.py <Windows, Linux or macOS> <app, app-checks, host, start, desktop,
# platform, built or generated-files>
# Runs the steps of the part that belong to the system. Four parts test the desktop app on Windows and Linux, in three
# jobs of tests.yml: app publishes it, and app-checks then checks its licenses and provides the app of the base branch
# in the same job, host lints the Rust code and asks the host the questions of host-questions, and start compares the
# start of both apps. On macOS, desktop holds the steps of all four and the tests of the real app, which are jobs of
# their own in tests.yml on the other systems. platform runs the tests of the shared Python code, on Windows and Linux
# in tests.yml. mac-tests.yml runs desktop and platform on macOS. built starts the desktop app from the folder of a
# build in Debug, as Visual Studio does, in the job build of tests.yml. generated-files runs the C# tests of the
# generated files in the job of tests.yml with that name, which tests the Rust host on Windows too. They belong to
# desktop on macOS, and the job csharp-tests of tests.yml runs them on Linux.
# On Windows and Linux the steps run one after the other. On macOS, step_run.py runs most steps beside each other, those
# that need the published app after the publish. Then the tests of the real app, which nothing may slow down, and the
# comparison of the start, which measures time, run alone. A step runs only while the steps that it needs passed, and
# every other step runs in any case. Prints each step's output in a group of its own, notes the start and the end of
# each in the file system-checks.txt of RUNNER_TEMP, a failed download as unavailable, and exits 1 when a step failed.
# BASH_PROGRAM is the Bash that runs the scripts, by default the first on the PATH, and DESKTOP_PYTHON the Python with
# the packages of the system, by default python3.
import os
import sys
from dataclasses import replace
from pathlib import Path

from beside import Beside
from check_part import Part
from check_step import Step
from check_system import System
from file_kinds import CHECKS, DESKTOP_HOST
from report import fail
from step_notes import BASE_APP, DOWNLOADS_END, NOTES_FILE
from step_run import BASH, StepRun
from text_files import ENCODING

PLATFORM_TESTS = f"{CHECKS}/platform-tests"
REAL_APP_TESTS = f"{CHECKS}/real-app-tests"
BUILD = Path(".build").resolve().as_posix()

# The word for the desktop app in the arguments of notices.py, notices_cases.sh and RunQuestions.ts.
DESKTOP_KIND = "desktop"


# What the text file with the name beside this script holds.
def text_beside(name: str) -> str:
    return Path(__file__).with_name(name).read_text(encoding=ENCODING)


RUST_TARGET = text_beside("CargoFolder.txt")

# The setting of Cargo that leaves the crate of the host unoptimized, to shorten its link step.
UNOPTIMIZED_HOST = text_beside("UnoptimizedHost.txt")

PACKAGES = "Install SciPy, psutil and Tree-sitter from PyPI"
PUBLISH = "Publish"
PUBLISH_AGAIN = "Publish again without a change"
COPY_CRATES = "Copy the compiled crates for the steps beside the publish"
RUST_LINT = "Rust lint"
UNOPTIMIZED_PUBLISH = "Publish with an unoptimized host"
ASKING_APP = "Build the app that asks its host"
NATIVE_PART = "Compile the native part of the tests of the real app"
RELEASE = "Release each key and mouse button and empty the clipboard"
READY_MAC = "Get the Mac ready for the tests of the real app"
PROVIDE_BASE = "Provide the app to compare the start with"
PYTHON = os.environ.get("DESKTOP_PYTHON", "python3")

# The window manager of linux_session.sh, under which the app asks its host and its start is compared.
XFWM4 = "xfwm4"

# Turns the lint of the TypeScript files off, because the job typescript-lint of tests.yml lints them.
NO_LINT = {"LintScripts": "false"}

# The classes of C# tests of the generated files, whose result depends on the system, because each system has its own
# rules for file names.
GENERATED_FILE_TESTS = ("GeneratedFileTests", "FileNameDateTests")

# The folder for the notes on the steps, the output of those that run beside others and what they hand to each other.
TEMP = Path(os.environ["RUNNER_TEMP"])

# The folder with the published app that the steps on macOS start, while another publish writes .publish/macOS again.
TESTED_APP = ".build/tested-app"

# The copies of the compiled crates in which Cargo lints the Rust code and builds the app that asks its host on macOS,
# while it compiles the published app in RUST_TARGET.
LINT_CRATES = text_beside("LintCratesFolder.txt")
ASKING_CRATES = ".build/crates-of-asking-app"

# Passes once Cargo compiles the crate of the host itself. By then it compiled every other crate, and the page and the
# settings of the host are there.
HOST_COMPILES = ("pgrep", "-f", "crate-name PalworldRandomizer")

# Has MSBuild wait for the downloads that the shared Mac makes beside the publish, before it needs the crates.
WAIT_FOR_DOWNLOADS = {"CustomAfterMicrosoftCommonTargets": str(Path(CHECKS, "WaitForDownloads.targets").resolve())}


# The steps in the part, which a job of tests.yml runs on Windows and Linux. One Mac runs all of them, so on macOS they
# stay in Part.DESKTOP.
def in_part(part: Part, system: System, chosen: list[Step]) -> list[Step]:
    return chosen if system == System.MACOS else [replace(step, part=part) for step in chosen]


# The step that publishes the app for the system with the given name. On macOS it also copies the app to TESTED_APP.
def publish_step(system: System) -> Step:
    first = ("first", TESTED_APP) if system == System.MACOS else ()
    waiting = WAIT_FOR_DOWNLOADS if DOWNLOADS_END in os.environ else {}
    return Step(PUBLISH, [BASH, f"{CHECKS}/desktop_publish.sh", system, *first],
        environment={**NO_LINT, **waiting}, beside=Beside(is_gentle=False))


# The steps that a Mac runs because others run beside the publish. The second publish is a step of its own there, beside
# which the first start of the app in TESTED_APP runs.
def mac_publish_steps() -> list[Step]:
    return [
        Step(PUBLISH_AGAIN, [BASH, f"{CHECKS}/desktop_publish.sh", System.MACOS, "again", TESTED_APP],
            systems=(System.MACOS,), environment=NO_LINT, beside=Beside(needs=(PUBLISH,), is_gentle=False)),
        Step(COPY_CRATES, [BASH, f"{CHECKS}/copy_crates.sh", LINT_CRATES, ASKING_CRATES], systems=(System.MACOS,),
            beside=Beside(needs=(PUBLISH,), early_command=HOST_COMPILES, is_gentle=False)),
    ]


# The step that checks the licenses of the published app.
def license_step() -> Step:
    return Step("Licenses of everything in the desktop app", [PYTHON, "-B", f"{CHECKS}/notices.py", DESKTOP_KIND],
        beside=Beside(needs=(PUBLISH,)))


# The steps that publish the app with a host that Cargo does not optimize, which differs in nothing else, and that run
# the cases of the check of the licenses on it. On macOS, the published app stands in for it.
def unoptimized_steps(system: System) -> list[Step]:
    return [
        Step(UNOPTIMIZED_PUBLISH, ["dotnet", "publish", DESKTOP_HOST, f"-p:PublishProfile={system}",
            f"-p:CargoOptions=--release --locked --config {UNOPTIMIZED_HOST}"], systems=(System.WINDOWS, System.LINUX),
            environment=NO_LINT),
        Step("Licenses of everything in the desktop app, failing cases",
            [BASH, f"{CHECKS}/notices_cases.sh", DESKTOP_KIND, PYTHON], systems=(System.LINUX,), needs_all=True),
    ]


# The steps that check the Rust code of the app with the crates in the folder, with the variable of the Python packages.
def rust_steps(crates: str, packages: dict[str, str]) -> list[Step]:
    return [
        Step(RUST_LINT, ["cargo", "clippy", "--release", "--locked", "--target-dir", f"../{crates}"],
            needs_all=True, folder=DESKTOP_HOST, beside=Beside(needs=(COPY_CRATES,))),
        Step("Unused private Rust names",
            [PYTHON, "-B", f"{CHECKS}/rust_unused.py", DESKTOP_HOST, crates], needs_all=True,
            environment=packages, beside=Beside(needs=(RUST_LINT,), after=(PACKAGES,))),
    ]


# The step with the name that releases what a test left pressed on a Mac and empties the clipboard. It runs whatever
# became of the other steps. clean_mac.py does neither, and a test that was killed cannot.
def release_step(name: str, beside: Beside | None = None) -> Step:
    return Step(name, [BASH, f"{REAL_APP_TESTS}/mac_release.sh"], systems=(System.MACOS,), beside=beside)


# The step that provides the app of the base branch for the system with the given name.
def base_step(system: System) -> Step:
    return Step(PROVIDE_BASE, [BASH, f"{CHECKS}/desktop_publish_base.sh", system, ".build/base", BASE_APP],
        needs_all=True, environment=NO_LINT, beside=Beside(needs=(PUBLISH,), is_gentle=False))


# The steps that get a Mac ready for the steps that start the app in the folder. Cargo compiles the native part in a
# folder of its own within RUST_TARGET. The step waits for COPY_CRATES all the same, because the downloaded crates of
# that folder are there by then.
def ready_mac_steps(app_folder: str, native_part: str) -> list[Step]:
    return [
        release_step(RELEASE, Beside()),
        Step(NATIVE_PART, [BASH, f"{REAL_APP_TESTS}/native_part.sh", native_part], systems=(System.MACOS,),
            beside=Beside(needs=(COPY_CRATES,), is_urgent=True)),
        Step(READY_MAC, [BASH, f"{REAL_APP_TESTS}/tools.sh", native_part], systems=(System.MACOS,), minutes=5,
            beside=Beside(needs=(NATIVE_PART,), after=(RELEASE,), is_gentle=False, is_urgent=True)),
        Step("First start of the app on the Mac", [BASH, f"{REAL_APP_TESTS}/mac_first_start.sh", app_folder],
            systems=(System.MACOS,), beside=Beside(needs=(PUBLISH, READY_MAC), is_gentle=False)),
    ]


# The steps that test the app in the folder on a Mac, with the variable of the folder of .NET.
def mac_app_steps(app_folder: str, native_part: str, runtime: dict[str, str]) -> list[Step]:
    return [
        Step("Tests of the real app", ["node", f"{REAL_APP_TESTS}/RunMac.ts", app_folder, native_part],
            systems=(System.MACOS,), needs=(PUBLISH, READY_MAC), environment=runtime, minutes=5),
        release_step("Release what the tests left pressed and empty the clipboard"),
    ]


# The steps that ask the host of the app and the made-up host of the interface tests the same questions, with the folder
# of the crates and the variable of the folder of .NET. On macOS they start once the page of the app is there, and the
# questions wait for the Mac to be ready.
def question_steps(crates: str, runtime: dict[str, str]) -> list[Step]:
    questions = f"{CHECKS}/host-questions"
    return [
        Step(ASKING_APP, ["node", f"{questions}/BuildAskingApp.ts", crates], needs=(UNOPTIMIZED_PUBLISH,),
            minutes=10, beside=Beside(needs=(COPY_CRATES,), is_urgent=True)),
        Step("Host questions", ["node", f"{questions}/RunQuestions.ts", DESKTOP_KIND, PYTHON], needs=(ASKING_APP,),
            session=XFWM4, environment=runtime, minutes=10,
            beside=Beside(needs=(ASKING_APP,), after=(READY_MAC,), is_gentle=False, is_urgent=True)),
    ]


# The steps that compare the start of the app at the path with that of an app of the base branch, and those that test
# this comparison, with the variables of the Python packages and of the folder of .NET.
def speed_steps(app: str, packages: dict[str, str], runtime: dict[str, str]) -> list[Step]:
    speed = {"PYTHONPATH": os.pathsep.join([packages["PYTHONPATH"], PLATFORM_TESTS])}
    return [
        Step("Desktop start speed decision tests", [PYTHON, "-B", f"{CHECKS}/desktop_speed_cases.py"],
            environment=speed, beside=Beside(after=(PACKAGES,))),
        Step("Choice of the app to compare with, passing and failing cases",
            [BASH, f"{CHECKS}/base_app_download_cases.sh"], systems=(System.LINUX,)),
        Step("Desktop start speed against the base branch",
            [PYTHON, "-B", f"{CHECKS}/desktop_speed.py", "${BASE_APP}", "${BASE_COMMIT}", app], needs=(PROVIDE_BASE,),
            session=XFWM4, environment={**speed, **runtime}),
    ]


# The steps that start the app from the folder of a build, with the variable of the Python packages.
def built_steps(packages: dict[str, str]) -> list[Step]:
    return [
        Step("Start and end of the app that the build made", [PYTHON, "-B", f"{PLATFORM_TESTS}/live_built_app.py"],
            Part.BUILT, systems=(System.WINDOWS,), environment={**packages,
            "DESKTOP_APP": ".build/Debug/PalworldRandomizer.Desktop/PalworldRandomizer.AppProcess.exe"}),
    ]


# The step that runs the class of GENERATED_FILE_TESTS in the part on the system, and that fails when its filter matches
# no test. On macOS it builds them in a checkout of its own, because the publish writes the same files, and after the
# class before it, which uses that checkout too.
def generated_file_step(part: Part, system: System, tests: str, before: tuple[str, ...]) -> Step:
    apart = [BASH, f"{CHECKS}/run_apart.sh"] if system == System.MACOS else []
    return Step(f"C# tests {tests}",
        [*apart, "dotnet", "test", f"{CHECKS}/csharp-tests/CSharpTests.csproj", "-p:WithHost=false", "--filter",
        f"FullyQualifiedName~.{tests}.", "--", "RunConfiguration.TreatNoTestsAsError=true"], part, systems=(system,),
        beside=Beside(after=(COPY_CRATES, *(f"C# tests {each}" for each in before))))


# The steps that run GENERATED_FILE_TESTS on Windows and macOS, one for each class.
def generated_file_steps() -> list[Step]:
    return [generated_file_step(part, system, tests, GENERATED_FILE_TESTS[:index])
        for part, system in ((Part.GENERATED_FILES, System.WINDOWS), (Part.DESKTOP, System.MACOS))
        for index, tests in enumerate(GENERATED_FILE_TESTS)]


# The steps of the part platform.
def platform_steps() -> list[Step]:
    return [Step("Tests of the shared Python code", [BASH, f"{CHECKS}/platform_tests.sh"], Part.PLATFORM)]


# The steps of all systems in their order, for the system with the given name.
def steps(system: System) -> list[Step]:
    app_folder = TESTED_APP if system == System.MACOS else f".publish/{system}"
    app = f"{app_folder}/PalworldRandomizer{'.exe' if system == System.WINDOWS else ''}"
    native_part = ".build/real-app"
    packages = {"PYTHONPATH": f"{BUILD}/python-packages"}
    # The folder in which the app finds .NET on a Mac of GitHub.
    runtime = {"DOTNET_ROOT": str(Path.home() / ".dotnet")} if system == System.MACOS else {}
    return [
        # tests.yml installs them before the parts that need them.
        Step(PACKAGES,
            [BASH, f"{CHECKS}/desktop_packages.sh", PYTHON], systems=(System.MACOS,), is_download=True,
            environment={"PIP_VENV": f"{BUILD}/pip", "PACKAGES": packages["PYTHONPATH"]},
            beside=Beside(after=(COPY_CRATES,))),
        *in_part(Part.APP, system, [publish_step(system)]),
        *mac_publish_steps(),
        *in_part(Part.APP_CHECKS, system, [license_step()]),
        *in_part(Part.HOST, system, unoptimized_steps(system)),
        *in_part(Part.HOST, system, rust_steps(LINT_CRATES if system == System.MACOS else RUST_TARGET, packages)),
        *in_part(Part.APP_CHECKS, system, [base_step(system)]),
        *ready_mac_steps(app_folder, native_part),
        *in_part(Part.HOST, system, question_steps(ASKING_CRATES if system == System.MACOS else RUST_TARGET, runtime)),
        *mac_app_steps(app_folder, native_part, runtime),
        # The part start gets the app of the base branch from the job that ran the part app-checks.
        *([] if system == System.MACOS else in_part(Part.START, system, [base_step(system)])),
        *in_part(Part.START, system, speed_steps(app, packages, runtime)),
        *built_steps(packages),
        *generated_file_steps(),
        *platform_steps(),
    ]


# The steps of the part that belong to the system.
def steps_of(system: System, part: Part) -> list[Step]:
    return [step for step in steps(system) if step.part == part and system in step.systems]


# Runs the steps of the part on the system, and returns the names of those that failed.
def run_part(system: System, part: Part, notes) -> list[str]:
    return StepRun(system, notes, TEMP).run(steps_of(system, part))


# Runs the part on the system, and exits 1 when a step failed or none belongs to them.
def main(system: str, part: str) -> None:
    if system not in list(System) or part not in list(Part) or not steps_of(System(system), Part(part)):
        fail(f"No step belongs to the part {part} on {system}.")

    with open(TEMP / NOTES_FILE, "a", encoding=ENCODING) as notes:
        failed = run_part(System(system), Part(part), notes)

    print(f"Failed: {', '.join(failed)}" if failed else f"Every step of the part {part} passed on {system}.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main(*sys.argv[1:])
