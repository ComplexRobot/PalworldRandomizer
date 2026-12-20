# Each run: value in .github/workflows/tests.yml holds one line of script, written on one line
# of the file or as a literal (|) block, so a folded (>) value fails. Reads every YAML document
# in the file with PyYAML and follows aliases; GitHub Actions takes no merge keys (<<).
import yaml

from report import fail, fail_on_any

PATH = ".github/workflows/tests.yml"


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


# The number of lines of script that the run: value holds.
def script_lines(run):
    return sum(1 for line in run.value.split("\n") if line.strip())


with open(PATH, encoding="utf-8", newline="") as file:
    runs = [run for document in yaml.compose_all(file, yaml.SafeLoader) for run in run_values(document, set())]
if not runs:
    fail(f"No run: step found in {PATH}")
offenders = [f"{PATH} line {run.start_mark.line + 1}: {script_lines(run)} lines of script" for run in runs
    if script_lines(run) != 1 or (run.start_mark.line != run.end_mark.line and run.style != "|")]
print(f"{len(runs)} run: values checked.")
fail_on_any(offenders, "run: values that do not hold one line of script",
    "Move each script into its own file in .github/checks/ and run that file in one line.")
