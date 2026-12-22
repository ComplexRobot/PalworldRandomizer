# Trial only: runs the browser check with the old and the new server in turn, each on a cold file cache, and prints for
# each run the seconds to Chromium's first reply, how long tasks waited for the disk and the megabytes read.
import re
import subprocess
import sys

NUMBER = int(sys.argv[1])


def stalled(kind):
    text = open(f"/proc/pressure/{kind}").read()
    return int(re.search(r"some .*total=(\d+)", text)[1]) / 1e6


def megabytes_read():
    text = open("/proc/vmstat").read()
    return int(re.search(r"pgpgin (\d+)", text)[1]) / 1024


for turn in range(6):
    arm = ("old", "new")[(NUMBER + turn) % 2]

    if turn:
        subprocess.run("sync; echo 3 | sudo tee /proc/sys/vm/drop_caches", shell=True, check=True, stdout=-3)

    before = stalled("io"), stalled("cpu"), megabytes_read()
    process = subprocess.Popen(["python3", "-B", f".github/checks/trial_{arm}.py"], stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True)
    reply, spent, output = None, None, []

    for line in process.stdout:
        output.append(line)

        if line.startswith("FIRST_REPLY") and reply is None:
            reply = line.split()[1]
            after = stalled("io"), stalled("cpu"), megabytes_read()
            spent = [round(end - start, 1) for start, end in zip(before, after)]

    code = process.wait()
    requests = re.search(r"(\d+) requests reached", "".join(output))
    print("TRIAL", NUMBER, turn, arm, "reply", reply, "io_cpu_mb", spent, "exit", code,
        "requests", requests and requests[1], flush=True)

    if code:
        print("".join(line[:300] for line in output if "##" in line or "::error" in line))
