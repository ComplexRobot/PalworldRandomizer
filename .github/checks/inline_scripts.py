# Every step's run: value in .github/workflows/tests.yml, in every job, holds exactly one line
# of script. A line of script is a line of the file that holds part of the value other than
# quote marks, counted the same way for a plain, quoted, literal (|) or folded (>) value, so a
# block scalar with one line of script passes and an empty value fails. In a double-quoted value each escaped line break (\n, \x0a, \u000a,
# \U0000000a) adds a line. Prints the number of run: steps checked per job and each step with
# another count; fails on any such step, on zero run: steps, on a file it cannot read, and on
# a job or step written in flow style ({ } or [ ]), which it does not read.
# Reads the file line by line by indentation; it does not parse YAML in general. It finds
# jobs under a top-level jobs: key and steps under each job's steps: key. It does not follow
# anchors, aliases or merge keys, and does not read a quoted key such as "run":.
import re
import sys

PATH = ".github/workflows/tests.yml"
BLOCK_HEADER = re.compile(r"^[|>][0-9+-]*\s*(#.*)?$")
LINE_BREAK_ESCAPE = re.compile(r"\\(x0[aA]|u000[aA]|U0000000[aA]|.)")
LINE_BREAKS = {"n", "x0a", "x0A", "u000a", "u000A", "U0000000a", "U0000000A"}


def indent(line):
    return len(line) - len(line.lstrip(" "))


def is_content(line):
    stripped = line.strip()
    return stripped != "" and not stripped.startswith("#")


def key_value(text):
    match = re.match(r"^([A-Za-z0-9_-]+):(?:\s+(.*))?$", text)
    if not match:
        return None, None
    return match.group(1), (match.group(2) or "").strip()


def block_end(lines, start, parent):
    # Index of the first content line after start whose indentation is at most parent.
    end = start + 1
    while end < len(lines) and (not is_content(lines[end]) or indent(lines[end]) > parent):
        end += 1
    return end


def escaped_line_breaks(value):
    if not value.startswith('"'):
        return 0
    return sum(1 for escape in LINE_BREAK_ESCAPE.findall(value) if escape in LINE_BREAKS)


def script_lines(lines, number, key_indent, value):
    # Lines of script the value spans, plus the escaped line breaks of a double-quoted value.
    end = block_end(lines, number, key_indent)
    following = [line.strip() for line in lines[number + 1:end]]
    if BLOCK_HEADER.match(value):
        return sum(1 for line in lines[number + 1:end] if line.strip() and indent(line) > key_indent), end
    written = ([value] if not value.startswith("#") else []) + [
        line for line in following if not line.startswith("#")]
    script = [line for line in written if line.strip("\"' ")]
    return len(script) + escaped_line_breaks(" ".join(written)), end


def unquote(value):
    if value[:1] in ("'", '"') and value.find(value[0], 1) > 0:
        return value[1:value.find(value[0], 1)]
    return re.sub(r"\s+#.*$", "", value)


def check_step(lines, start, end, item_indent):
    # Returns (name, run line number, script line count) or None when the step has no run:.
    first = lines[start][item_indent + 1:]
    if first.strip().startswith(("{", "[")):
        raise ValueError(f"line {start + 1}: a step in flow style")
    if is_content(first):
        key_indent = item_indent + 1 + indent(first)
    else:
        # A bare dash: the step's keys start on the next content line.
        keys = [number for number in range(start + 1, end) if is_content(lines[number])]
        if not keys:
            return None
        key_indent = indent(lines[keys[0]])
    name = None
    run = None
    number = start
    while number < end:
        line = lines[number]
        text = line[key_indent:] if number == start else line.strip()
        if number != start and (not is_content(line) or indent(line) != key_indent):
            number += 1
            continue
        key, value = key_value(text)
        if key == "name" and name is None:
            name = unquote(value)
        if key == "run":
            count, after = script_lines(lines, number, key_indent, value)
            run = (number + 1, count)
            number = after
            continue
        number += 1
    if run is None:
        return None
    return name or f"step at line {start + 1}", run[0], run[1]


def steps_end(lines, start, steps_indent):
    # A sequence may sit at the same indentation as its steps: key.
    end = start + 1
    while end < len(lines) and (not is_content(lines[end]) or indent(lines[end]) > steps_indent
                                or indent(lines[end]) == steps_indent and lines[end].strip().startswith("-")):
        end += 1
    return end


def check_steps(lines, start, end, steps_indent):
    items = [
        number for number in range(start + 1, end)
        if is_content(lines[number]) and indent(lines[number]) >= steps_indent
        and lines[number].strip().startswith("-")]
    if not items:
        return []
    item_indent = indent(lines[items[0]])
    items = [number for number in items if indent(lines[number]) == item_indent]
    results = []
    for position, item in enumerate(items):
        item_end = items[position + 1] if position + 1 < len(items) else end
        step = check_step(lines, item, item_end, item_indent)
        if step:
            results.append(step)
    return results


def check_jobs(lines):
    starts = [number for number, line in enumerate(lines) if indent(line) == 0 and line.rstrip() == "jobs:"]
    if len(starts) != 1:
        raise ValueError("no single top-level jobs: key on a line of its own")
    jobs_end = block_end(lines, starts[0], 0)
    content = [number for number in range(starts[0] + 1, jobs_end) if is_content(lines[number])]
    if not content:
        raise ValueError("no job under jobs:")
    job_indent = indent(lines[content[0]])
    job_lines = [number for number in content if indent(lines[number]) == job_indent]
    jobs = {}
    for number in job_lines:
        key, value = key_value(lines[number].strip())
        if key is None or value and not value.startswith("#"):
            raise ValueError(f"line {number + 1}: a job not written as a key on a line of its own")
        job_end = block_end(lines, number, job_indent)
        inner_lines = [inner for inner in range(number + 1, job_end) if is_content(lines[inner])]
        steps = []
        for inner in inner_lines:
            inner_key, inner_value = key_value(lines[inner].strip())
            if inner_key != "steps" or indent(lines[inner]) != indent(lines[inner_lines[0]]):
                continue
            if inner_value and not inner_value.startswith("#"):
                raise ValueError(f"line {inner + 1}: steps in flow style")
            steps = check_steps(lines, inner, steps_end(lines, inner, indent(lines[inner])), indent(lines[inner]))
        jobs[key] = steps
    return jobs


try:
    with open(PATH, encoding="utf-8") as workflow:
        lines = workflow.read().split("\n")
    jobs = check_jobs(lines)
except (OSError, UnicodeDecodeError, ValueError) as error:
    print(f"::error::Cannot read {PATH}: {error}")
    sys.exit(1)
offenders = []
for job, steps in jobs.items():
    print(f"{job}: {len(steps)} run: steps checked")
    for name, number, count in steps:
        if count != 1:
            offenders.append(f"{job} / {name} (line {number}): {count} lines of script")
total = sum(len(steps) for steps in jobs.values())
if total == 0:
    print(f"::error::No run: step found in {PATH}")
    sys.exit(1)
if offenders:
    print(f"::error::{len(offenders)} run: steps in {PATH} do not hold exactly one line of script")
    print("\n".join(offenders))
    print("Move each script into its own file in .github/checks/ and run that file in one line.")
    sys.exit(1)
print(f"Each of the {total} run: steps holds one line of script.")
