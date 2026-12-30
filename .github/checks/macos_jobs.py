# Usage: python -B .github/checks/macos_jobs.py, with PyYAML on the PYTHONPATH.
# Fails when a run of TESTS_WORKFLOW can start more than LIMIT jobs on a Mac, the number that it needs. GitHub gives the
# account five Macs at once, and the runs of all pull requests share them. Fails also when no job of that workflow asks
# for a Mac, and when a job of another one does, because the runs of both would add up.
#
# GitHub starts one job per combination of a matrix. A job on a Mac may have a matrix with the rows of include alone,
# each of which is one job, or with the list of one key alone. The check cannot count the jobs of another matrix, and
# fails on it when one of its runners is a Mac.
#
# Reads each workflow with PyYAML, which replaces each alias with the value of its anchor. A runs-on is a label, a list
# of labels or a group with labels, or it reads one key of the job's matrix, from the key's list and the rows of
# include. Fails on each job whose system these do not tell, such as one with another expression, a group without
# labels, a label of no known system or a call of another workflow. Fails when it finds no workflow and when a workflow
# has no job.
import enum
import pathlib
import re

import yaml

from report import fail, fail_on_any
from text_files import ENCODING

WORKFLOWS = pathlib.Path(".github", "workflows")
SUFFIXES = {".yml", ".yaml"}
LIMIT = 4
TESTS_WORKFLOW = "tests.yml"

# The starts of the labels of GitHub's macOS runners, whose images with a beta of Xcode are named xcode, and of the
# label macOS of a self-hosted runner, and the starts of the labels of the other systems.
MAC_LABEL = re.compile(r"(macos|xcode)(-|$)", re.IGNORECASE)
OTHER_LABEL = re.compile(r"(ubuntu|windows|linux)(-|$)", re.IGNORECASE)

# A runs-on that reads one key of the matrix.
MATRIX_VALUE = re.compile(r"\$\{\{\s*matrix\.([\w-]+)\s*\}\}")

INCLUDE = "include"


# What a runs-on tells of the system of its runner.
class System(enum.Enum):
    MAC = enum.auto()
    OTHER = enum.auto()
    UNKNOWN = enum.auto()


# The system that the runner's labels name: one label, a list of labels or a group with its labels.
def named_system(runner):
    labels = runner.get("labels") if isinstance(runner, dict) else runner
    labels = [str(label) for label in (labels if isinstance(labels, list) else [labels])]

    if any("${{" in label for label in labels):
        return System.UNKNOWN

    if any(map(MAC_LABEL.match, labels)):
        return System.MAC
    return System.OTHER if any(map(OTHER_LABEL.match, labels)) else System.UNKNOWN


# The matrix of the job, or None when it has none.
def matrix_of(job):
    return (job.get("strategy") or {}).get("matrix")


# The values that the matrix gives the key, in the key's list and in the rows of include. An expression in place of a
# list, of include or of the matrix comes as a value itself.
def matrix_values(matrix, key):
    if not isinstance(matrix, dict):
        return [matrix]
    rows = matrix.get(INCLUDE, [])

    if not isinstance(rows, list):
        return [rows]
    values = matrix.get(key, [])
    return (values if isinstance(values, list) else [values]) + [row[key] for row in rows if key in row]


# The systems of the runners of the job, one for each value that its runs-on can have.
def systems_of(job):
    runner = job.get("runs-on")
    read = MATRIX_VALUE.fullmatch(runner) if isinstance(runner, str) else None
    return [named_system(value) for value in matrix_values(matrix_of(job), read[1])] if read else [
        named_system(runner)]


# Whether the systems leave open on which one the job runs.
def is_unknown(systems):
    return System.UNKNOWN in systems or not systems


# How many Macs the job with runners of these systems asks for, or None when its matrix does not tell.
def mac_count(job, systems):
    matrix = matrix_of(job)

    if System.MAC not in systems:
        return 0

    if matrix is None:
        return 1

    if not isinstance(matrix, dict) or len(matrix) != 1:
        return None
    (values,) = matrix.values()

    if not isinstance(values, list):
        return None

    # A runner that is the same for all combinations gets each of them.
    return len(values) if len(systems) == 1 else systems.count(System.MAC)


# What the jobs of the workflow at the path break.
def broken_rules(path, jobs):
    systems = {name: systems_of(job) for name, job in jobs.items()}
    broken = [f"{path.as_posix()}: job {name}: cannot tell the system of its runner, runs-on: {job.get('runs-on')}"
        for name, job in jobs.items() if is_unknown(systems[name])]
    counts = {name: mac_count(job, systems[name]) for name, job in jobs.items() if not is_unknown(systems[name])}
    broken += [f"{path.as_posix()}: job {name}: cannot count the Macs of its matrix."
        for name, count in counts.items() if count is None]
    macs = {name: count for name, count in counts.items() if count}

    if path.name != TESTS_WORKFLOW:
        return broken + [f"{path.as_posix()}: job {name}: only {TESTS_WORKFLOW} may ask for a Mac." for name in macs]

    if not broken and not macs:
        broken.append(f"{path.as_posix()}: no job asks for a Mac.")

    if sum(macs.values()) > LIMIT:
        named = ", ".join(f"{count} by {name}" for name, count in macs.items())
        broken.append(f"{path.as_posix()}: {sum(macs.values())} Macs: {named}. The limit is {LIMIT} Macs per run.")
    return broken


# The jobs of the workflow at the path. Fails when it has none.
def jobs_of(path):
    jobs = yaml.safe_load(path.read_text(encoding=ENCODING)).get("jobs")

    if not jobs:
        fail(f"No job found in {path.as_posix()}")
    return jobs


# Checks the workflows, and exits with 1 when one breaks a rule.
def main():
    paths = sorted(path for path in WORKFLOWS.glob("*") if path.suffix in SUFFIXES)

    if not paths:
        fail(f"No workflow found in {WORKFLOWS.as_posix()}")

    if WORKFLOWS / TESTS_WORKFLOW not in paths:
        fail(f"No {TESTS_WORKFLOW} found in {WORKFLOWS.as_posix()}")
    offenders = [rule for path in paths for rule in broken_rules(path, jobs_of(path))]
    print(f"{len(paths)} workflows checked for jobs on a Mac.")
    fail_on_any(offenders, "breaks of the rules for Macs",
        f"All pull requests share five Macs, and a run gets at most {LIMIT}. Add the work to a job on a Mac in "
        f"{TESTS_WORKFLOW}, give a job on a Mac a matrix with the rows of include or with one list alone, and name each "
        "runner by a label of its system.")


if __name__ == "__main__":
    main()