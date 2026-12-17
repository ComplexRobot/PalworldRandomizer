# Trial for #161, not for landing. Reads the SARIF 2.1 error logs in the folder named by the
# first argument and prints each result the compiler marked as suppressed in source, and each
# IDE0079 result. Then sets every `#pragma warning disable` and SuppressMessage attribute in the
# tracked C# files of the projects against those results. A pragma covers its lines up to the
# restore of the same ID or the end of the file. An attribute covers the lines from itself to
# the first `;` after it, or to the brace that closes the first `{` after it. A suppression is
# needed when a suppressed result of its ID lies on those lines. Exits 1 when a suppression is
# unneeded or when the folder holds no SARIF 2.1 log.
import json
import pathlib
import re
import subprocess
import sys
from urllib.parse import unquote, urlparse

PRAGMA = re.compile(r"^\s*#pragma\s+warning\s+(disable|restore)\s+([^/]+)")
ATTRIBUTE = re.compile(r"SuppressMessage(?:Attribute)?\(\s*\"[^\"]*\"\s*,\s*\"([^\":]+)")


def tracked_sources():
    output = subprocess.run(["git", "ls-files", "PalworldRandomizer.*/*.cs"], capture_output=True, check=True)
    return output.stdout.decode("utf-8").split()


def source_path(uri, sources):
    path = unquote(urlparse(uri).path if uri.startswith("file:") else uri).replace("\\", "/")
    matches = [source for source in sources if path.endswith("/" + source) or path == source]
    return matches[0] if matches else path


def suppressed_results(folder, sources):
    logs = sorted(pathlib.Path(folder).glob("*.sarif"))
    results = []
    versions = []
    for log in logs:
        data = json.loads(log.read_text(encoding="utf-8-sig"))
        versions.append(data.get("version"))
        found = [result for run in data.get("runs", []) for result in run.get("results", [])]
        print(f"{log.name}: SARIF version {data.get('version')}, {len(found)} results")
        for result in found:
            if not result.get("suppressions") and result.get("ruleId") != "IDE0079":
                continue
            location = result["locations"][0]["physicalLocation"]
            path = source_path(location["artifactLocation"]["uri"], sources)
            line = location["region"]["startLine"]
            entries = result.get("suppressions", [])
            kinds = [entry.get("kind") for entry in entries]
            justifications = [entry.get("justification") for entry in entries]
            print(f"    {result['ruleId']} {path}:{line} suppressions={kinds} justifications={justifications}")
            results.append((result["ruleId"], path, line))
    if not logs or any(version != "2.1.0" for version in versions):
        print(f"::error::Expected SARIF 2.1.0 logs in {folder}, found versions {versions}.")
        sys.exit(1)
    return results


def attribute_end(lines, start):
    depth = 0
    for number in range(start, len(lines)):
        text = lines[number] if number > start else lines[number].split("]", 1)[-1]
        for character in text:
            if character == ";" and depth == 0:
                return number + 1
            if character == "{":
                depth += 1
            if character == "}":
                depth -= 1
                if depth == 0:
                    return number + 1
    return len(lines)


def pragma_regions(path, lines):
    regions = []
    open_lines = {}
    for number, line in enumerate(lines, 1):
        match = PRAGMA.match(line)
        if not match:
            continue
        for rule in [rule.strip() for rule in match.group(2).split(",") if rule.strip()]:
            if match.group(1) == "disable":
                open_lines[rule] = number
            elif rule in open_lines:
                regions.append(("pragma", rule, path, open_lines.pop(rule), number))
    regions.extend(("pragma", rule, path, start, len(lines)) for rule, start in open_lines.items())
    return regions


def suppressions(sources):
    found = []
    for path in sources:
        lines = pathlib.Path(path).read_text(encoding="utf-8").split("\n")
        found.extend(pragma_regions(path, lines))
        for number, line in enumerate(lines):
            found.extend(
                ("attribute", match.group(1), path, number + 1, attribute_end(lines, number))
                for match in ATTRIBUTE.finditer(line)
            )
    return found


sources = tracked_sources()
results = suppressed_results(sys.argv[1], sources)
unneeded = 0
for kind, rule, path, first, last in suppressions(sources):
    needed = any(
        (found_rule, found_path) == (rule, path) and first <= line <= last
        for found_rule, found_path, line in results
    )
    unneeded += not needed
    verdict = "needed" if needed else "UNNEEDED"
    print(f"{verdict}: {kind} {rule} at {path}:{first}, covering lines {first} to {last}")
if unneeded:
    print(f"::error::{unneeded} source suppressions have no suppressed result of their ID on their lines.")
    sys.exit(1)
