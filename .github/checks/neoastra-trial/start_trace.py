# Usage: python3 -B start_trace.py <executable>
# Starts the host 8 times under strace and prints for each start the time from the web view to the page, the programs
# that it started and ended, and the longest times between two system calls of any of its processes in that span. Keeps
# the traces in the folder PICTURES. Needs strace.
import os
import re
import subprocess
import sys
import time
from pathlib import Path

folder = Path(os.environ["PICTURES"])
folder.mkdir(parents=True, exist_ok=True)

for number in range(8):
    trace, output = folder / f"trace-{number}.txt", folder / f"trace-{number}-output.txt"
    with open(output, "wb") as file:
        process = subprocess.Popen(["strace", "-f", "-ttt", "-s", "120", "-o", str(trace), sys.argv[1]], stdout=file,
            stderr=subprocess.STDOUT)
    started = time.time()
    while "Phase UIShown" not in output.read_text() and time.time() - started < 60:
        time.sleep(.05)
    time.sleep(.5)
    subprocess.run(["pkill", "-KILL", "-f", sys.argv[1]], check=False)
    subprocess.run(["pkill", "-KILL", "WebKit"], check=False)
    process.wait()
    phases = {line.split()[1]: int(line.split()[2]) / 1000 for line in output.read_text().splitlines()
        if line.startswith("Phase ")}
    begin, end = phases["WebViewOpened"], phases["PageOpened"]
    print(f"TRACE {number}: from the web view to the page {(end - begin) * 1000:.0f} ms")
    calls = [re.match(r"(\d+) +(\d+\.\d+) (.*)", line) for line in trace.read_text(errors="replace").splitlines()]
    calls = [(int(call[1]), float(call[2]), call[3]) for call in calls if call]
    for owner, at, text in calls:
        if re.match(r"execve\(|\+\+\+ (killed|exited with [1-9])|--- SIG(?!CHLD|RT)", text) and at < end:
            print(f"  {(at - begin) * 1000:7.0f} {owner} {text[:170]}")
    inside = [call for call in calls if begin <= call[1] <= end]
    gaps = sorted(((later[1] - call[1], call, later) for call, later in zip(inside, inside[1:])), reverse=True)[:4]
    for length, call, later in gaps:
        print(f"  GAP of {length * 1000:.0f} ms at {(call[1] - begin) * 1000:.0f}: {call[0]} {call[2][:150]}"
            f" => {later[0]} {later[2][:150]}")
