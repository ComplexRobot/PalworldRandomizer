# Fails on any build warning whose code starts with anything but NU or IL. Fails as well on any
# warning line the pattern below cannot read (a warning without a code, an upper case WARNING,
# any other form MSBuild reads as a warning), and when the log has fewer warning lines than the
# count in MSBuild's own "N Warning(s)" summary line.
import os
import re
import sys

with open(os.path.join(os.environ["RUNNER_TEMP"], "build.log"), encoding="utf-8", errors="replace") as log_file:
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
    path = match["file"].removeprefix(os.environ["GITHUB_WORKSPACE"] + os.sep)
    key = (path, match["position"] or "", match["code"])
    locations.setdefault(key, f"{path}({key[1]}): warning {match['code']}: {match['text']}")

outside = {key: text for key, text in locations.items() if not key[2].startswith(("NU", "IL"))}
print(f"MSBuild summary: {', '.join(f'{count} Warning(s)' for count in summaries) or 'none found'}.")
print(f"{len(lines)} warning lines in the build log, {len(unread)} the warning pattern cannot read.")
print(f"{len(locations)} warning locations in the build, {len(outside)} with a code outside NU and IL.")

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
if outside:
    print(f"::error::{len(outside)} warnings outside NU and IL")
    for key in sorted(outside):
        print(outside[key])
    failed = True
if failed:
    sys.exit(1)
print("Every warning line was read, and no warning is outside NU and IL.")
