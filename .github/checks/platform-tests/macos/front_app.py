import subprocess

LIMIT_SECONDS = 10


# The name and the process id of the app that is in front, as the system lists it, or why they could not be read. AppKit
# tells a process without a run loop only which app was in front at first, so the system's own command is asked.
def describe_front_app() -> str:
    try:
        return " ".join(_ask("info", "-only", "name,pid", _ask("front").strip()).split())
    except subprocess.SubprocessError as error:
        return f"unknown: {error}"


# The output of the command with which macOS lists the running apps.
def _ask(*arguments: str) -> str:
    return subprocess.run(["lsappinfo", *arguments], check=True, capture_output=True, text=True,
        timeout=LIMIT_SECONDS).stdout
