# Usage: python -B .github/checks/macos_jobs.py, with PyYAML on the PYTHONPATH.
# Fails when a run of a workflow in .github/workflows can start more than one macOS job. GitHub starts one job per
# combination of a matrix, so a macOS runner may stand only in the runs-on of one job without a matrix. The check counts
# no combinations: a job with a matrix fails when its runs-on or a value of the matrix that its runs-on reads names a
# macOS runner, also when exclude removes that value or one combination is left. Fails also when the needs of the macOS
# job leaves out another job of its workflow, so that a Mac is requested only once every other job ended.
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

WORKFLOWS = pathlib.Path(".github", "workflows")
SUFFIXES = {".yml", ".yaml"}
LIMIT = 1

# The starts of the labels of GitHub's macOS runners, whose images with a beta of Xcode are named xcode, of the label
# macOS of a self-hosted runner, and of the labels of the other systems.
MAC_LABEL = re.compile(r"(macos|xcode)(-|$)", re.IGNORECASE)
OTHER_LABEL = re.compile(r"(ubuntu|windows|linux)(-|$)", re.IGNORECASE)

# A runs-on that reads one key of the matrix.
MATRIX_VALUE = re.compile(r"\$\{\{\s*matrix\.([\w-]+)\s*\}\}")


# What a runs-on tells of the system of its runner.
class System(enum.Enum):
    MAC = enum.auto()
    OTHER = enum.auto()
    UNKNOWN = enum.auto()


# The system that the runner's labels name: one label, a list of labels or a group with its labels.
def named_system(runner):
    labels = runner.get("labels") if isinstance(runner, dict) else runner
    labels = labels if isinstance(labels, list) else [labels]
    if any("${{" in str(label) for label in labels):
        return System.UNKNOWN
    if any(MAC_LABEL.match(str(label)) for label in labels):
        return System.MAC
    return System.OTHER if any(OTHER_LABEL.match(str(label)) for label in labels) else System.UNKNOWN


# The matrix of the job, or None when it has none.
def matrix_of(job):
    return (job.get("strategy") or {}).get("matrix")


# The values that the matrix gives the key, in the key's list and in the rows of include. An expression in place of a
# list, of include or of the matrix comes as a value itself.
def matrix_values(matrix, key):
    if not isinstance(matrix, dict):
        return [matrix]
    rows = matrix.get("include", [])
    if not isinstance(rows, list):
        return [rows]
    values = matrix.get(key, [])
    return (values if isinstance(values, list) else [values]) + [row[key] for row in rows if key in row]


# The system of the job's runner: macOS when any value of the matrix that its runs-on reads names it, and unknown when
# a value does not tell its system or none is there.
def system_of(job):
    runner = job.get("runs-on")
    read = MATRIX_VALUE.fullmatch(runner) if isinstance(runner, str) else None
    systems = {named_system(value) for value in matrix_values(matrix_of(job), read[1])} if read else {
        named_system(runner)}
    if System.UNKNOWN in systems or not systems:
        return System.UNKNOWN
    return System.MAC if System.MAC in systems else System.OTHER


# The names of the other jobs of the workflow that the needs of the job, one name or a list, leaves out.
def left_out(name, jobs):
    needs = jobs[name].get("needs", [])
    return [other for other in jobs if other != name and other not in (needs if isinstance(needs, list) else [needs])]


# What the jobs of the workflow at the path break: each runner of an unknown system, more macOS jobs than LIMIT, and
# within the limit each job that the macOS job does not need.
def broken_rules(path, jobs):
    broken = [f"{path}: job {name}: cannot tell the system of its runner, runs-on: {job.get('runs-on')}"
        for name, job in jobs.items() if system_of(job) == System.UNKNOWN]
    mac_jobs = {name: matrix_of(job) is not None for name, job in jobs.items() if system_of(job) == System.MAC}
    if len(mac_jobs) > LIMIT or any(mac_jobs.values()):
        named = ", ".join(f"{name} with a matrix" if has_matrix else name for name, has_matrix in mac_jobs.items())
        broken.append(f"{path}: macOS jobs: {named}. The limit is {LIMIT} macOS job per run, without a matrix.")
    else:
        broken += [f"{path}: macOS job {name}: its needs leaves out {', '.join(left_out(name, jobs))}."
            for name in mac_jobs if left_out(name, jobs)]
    return broken


paths = sorted(path for path in WORKFLOWS.glob("*") if path.suffix in SUFFIXES)
if not paths:
    fail(f"No workflow found in {WORKFLOWS.as_posix()}")
offenders = []
for workflow in paths:
    found = yaml.safe_load(workflow.read_text(encoding="utf-8")).get("jobs")
    if not found:
        fail(f"No job found in {workflow.as_posix()}")
    offenders += broken_rules(workflow.as_posix(), found)
print(f"{len(paths)} workflows checked for macOS jobs.")
fail_on_any(offenders, "breaks of the rules for macOS jobs",
    "GitHub has few free macOS runners. Add the work as steps of the one macOS job, name every other job in its needs "
    "and name each runner by a label of its system.")
