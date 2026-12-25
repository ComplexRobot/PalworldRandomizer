# Reports of the checks: errors of GitHub Actions, lists of offending items and the place of an offending line.
import sys

# The word that ends the text of print_quietly for GitHub Actions.
PAUSE = "planted-case"


# Prints the text without letting GitHub Actions read a command in it, such as the error of a planted fault.
def print_quietly(text):
    print(f"::stop-commands::{PAUSE}")
    print(text)
    print(f"::{PAUSE}::")


# Prints the message as an error of GitHub Actions, at once, so that it stands before the output of a later process.
def print_error(message):
    print(f"::error::{message}", flush=True)


# Prints the message as a warning of GitHub Actions, at once, so that it stands before the output of a later process.
def print_warning(message):
    print(f"::warning::{message}", flush=True)


# Prints the message as an error of GitHub Actions and exits with 1.
def fail(message):
    print_error(message)
    sys.exit(1)


# Prints the number of the items and what they are as an error, then the items one per line and the advice, if any,
# unless the list of items is empty. Returns whether it printed them.
def report_any(items, what, advice=None):
    if not items:
        return False
    print_error(f"{len(items)} {what}")
    print("\n".join(items))

    if advice:
        print(advice)
    return True


# Reports the items as report_any does, and exits with 1 unless the list of items is empty.
def fail_on_any(items, what, advice=None):
    if report_any(items, what, advice):
        sys.exit(1)


# Exits with 1 when any of the reports printed its items.
def exit_if_any(reported):
    if any(reported):
        sys.exit(1)


# Fails on the error of an import that found no module, which names a library that the job did not install.
def not_installed(missing):
    fail(f"The Python library {missing.name} is not installed. The install step of the job must provide it.")


# The report of a line of the file at the path, by its number counted from 1: the path, the number and the text.
def at_line(path, number, text):
    return f"{path}:{number}: {text}"
