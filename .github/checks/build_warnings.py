# Fails on any build warning whose code starts with anything but NU or IL, anywhere in the
# solution. Also prints the count per code of every such warning. Fails as well on any
# warning line the pattern below cannot read (a warning without a code, an upper case
# WARNING, any other form MSBuild reads as a warning), and when the log has fewer warning
# lines than the count in MSBuild's own "N Warning(s)" summary line.
import collections
import os
import re
import sys

temp = os.environ["RUNNER_TEMP"]
workspace = os.environ["GITHUB_WORKSPACE"].replace("\\", "/").rstrip("/").lower() + "/"
with open(os.path.join(temp, "build.log"), encoding="utf-8", errors="replace") as log_file:
    log = [line.rstrip("\r\n") for line in log_file]

pattern = re.compile(
    r"^\s*(?P<file>.*?)(?:\((?P<position>[0-9,]+)\))?\s*:\s*warning\s+(?P<code>[A-Za-z]+[0-9]+)"
    r"\s*:\s*(?P<text>.*?)(?:\s+\[[^\]]*\])?$")
# Every line MSBuild reads as a warning has "warning", then maybe a code, then a colon, in
# any letter case. This is wider than the pattern above on purpose.
warning_line = re.compile(r"(?i)(?<![a-z])warning(?:[ \t]+[^:\s]*)?[ \t]*:")
lines = [line for line in log if ": warning " in line or warning_line.search(line)]
summaries = [re.fullmatch(r"\s*([0-9]+) Warning\(s\)\s*", line) for line in log]
summaries = [int(summary[1]) for summary in summaries if summary]
unread = []
locations = {}
for line in lines:
    match = pattern.match(line)
    if not match:
        unread.append(line)
        continue
    path = match["file"].replace("\\", "/")
    if path.lower().startswith(workspace):
        path = path[len(workspace):]
    position = match["position"] or ""
    key = (path.lower(), position, match["code"].upper())
    locations.setdefault(key, f"{path}({position}): warning {match['code']}: {match['text']}")

outside = {key: text for key, text in locations.items() if not key[2].startswith(("NU", "IL"))}
print(f"MSBuild summary: {', '.join(f'{count} Warning(s)' for count in summaries) or 'none found'}.")
print(f"{len(lines)} warning lines in the build log, {len(unread)} the warning pattern cannot read.")
print(f"{len(locations)} warning locations in the build, {len(outside)} with a code outside NU and IL.")
print("Remaining warnings outside NU and IL in the whole solution, count per code:")
for code, count in collections.Counter(key[2] for key in outside).most_common():
    print(f"    {code} {count}")

failed = False
if len(summaries) != 1:
    print(f"::error::The build log has {len(summaries)} 'N Warning(s)' summary lines instead of one")
    failed = True
elif len(lines) < summaries[0]:
    print(f"::error::MSBuild counted {summaries[0]} warnings, but only {len(lines)} warning lines were found")
    failed = True
if unread:
    print(f"::error::{len(unread)} warning lines in the build log that the warning pattern cannot read")
    for line in unread:
        print(line)
    failed = True
failing = [text for key, text in sorted(outside.items())]
if failing:
    print(f"::error::{len(failing)} warnings outside NU and IL in the whole build")
    for text in failing:
        print(text)
    failed = True
if failed:
    sys.exit(1)
print("Every warning line was read, and no warning is outside NU and IL in the whole build.")
