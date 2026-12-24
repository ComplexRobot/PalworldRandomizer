# Each run: value in the workflows of .github/workflows and in the action definitions of .github/actions holds one line
# of script, written on one line of the file or as a literal (|) block, so a folded (>) value fails. Finds the files by
# the patterns of FILES, so that it judges a new one without a change. Reads every YAML document in each file with
# PyYAML and follows aliases; GitHub Actions takes no merge keys (<<).
import pathlib

import yaml

from report import fail, fail_on_any

# GitHub reads the workflows in their folder alone, and an action from any folder.
FILES = (".github/workflows/*.yml", ".github/workflows/*.yaml", ".github/actions/**/action.yml",
    ".github/actions/**/action.yaml")


# Yields the scalar under every run key, in document order. An alias is its anchor's node, so a
# collection reached again is skipped and a scalar under a run key is yielded each time.
def run_values(node, seen):
    if not isinstance(node, yaml.CollectionNode) or node in seen:
        return
    seen.add(node)
    pairs = node.value if isinstance(node, yaml.MappingNode) else [(child, None) for child in node.value]

    for key, value in pairs:
        yield from run_values(key, seen)
        yield from run_values(value, seen)

        if isinstance(key, yaml.ScalarNode) and key.value == "run" and isinstance(value, yaml.ScalarNode):
            yield value


# The run: values of the file at the path.
def runs_of(path):
    with open(path, encoding="utf-8", newline="") as file:
        return [run for document in yaml.compose_all(file, yaml.SafeLoader) for run in run_values(document, set())]


# The number of lines of script that the run: value holds.
def script_lines(run):
    return sum(1 for line in run.value.split("\n") if line.strip())


paths = sorted(path for pattern in FILES for path in pathlib.Path().glob(pattern))
runs = [(path, run) for path in paths for run in runs_of(path)]

if not runs:
    fail("No run: value found in .github/workflows and .github/actions")
offenders = [f"{path.as_posix()} line {run.start_mark.line + 1}: {script_lines(run)} lines of script"
    for path, run in runs
    if script_lines(run) != 1 or (run.start_mark.line != run.end_mark.line and run.style != "|")]
print(f"{len(runs)} run: values in {len(paths)} files checked.")
fail_on_any(offenders, "run: values that do not hold one line of script",
    "Move each script into its own file in .github/checks/ and run that file in one line.")