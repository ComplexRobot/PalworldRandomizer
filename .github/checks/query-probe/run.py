"""Builds nothing. Runs the query probe once per mode with a time limit and prints its output."""
import subprocess
import sys
import time

probe = sys.argv[1]

for mode in sys.argv[2:]:
    print(f"=== {mode}", flush=True)
    start = time.monotonic()

    try:
        result = subprocess.run(["dotnet", probe, mode], capture_output=True, text=True, timeout=150)
        output, code = result.stdout + result.stderr, str(result.returncode)
    except subprocess.TimeoutExpired as expired:
        output = expired.stdout or ""
        output = output.decode(errors="replace") if isinstance(output, bytes) else output
        code = "killed after 150 s"

    print(output, flush=True)
    print(f"=== {mode} exit {code} after {time.monotonic() - start:.1f} s", flush=True)
