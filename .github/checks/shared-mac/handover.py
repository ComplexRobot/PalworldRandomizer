# What the steps of the job with a Mac hand to the later ones, through the files that the variables of GitHub Actions
# name.
import os
from pathlib import Path

from checks import ENCODING


# Adds the line with the name and the value to the file that the variable names.
def _add(variable: str, name: str, value: object) -> None:
    with open(os.environ[variable], "a", encoding=ENCODING) as file:
        file.write(f"{name}={value}\n")


# Sets an output of this step.
def set_output(name: str, value: object) -> None:
    _add("GITHUB_OUTPUT", name, value)


# Sets the outputs of this step that the file holds, each on a line of its own.
def add_outputs(file: Path) -> None:
    for line in file.read_text(encoding=ENCODING).splitlines():
        set_output(*line.split("=", 1))


# Leaves out the steps of the job that follow, because this Mac gets no further head.
def end_work() -> None:
    _add("GITHUB_ENV", "SHARED_MAC_DONE", "yes")