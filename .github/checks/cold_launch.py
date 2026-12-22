# Diagnostic only. Usage: python -B cold_launch.py <executable> <rounds> <cold or warm> <variant>...
# Launches the variants in turn, rounds times, each after the file cache was emptied when cold, and prints the
# milliseconds from the launch to each step.
import ctypes
import os
import re
import statistics
import subprocess
import sys
import tempfile
import time
from ctypes import wintypes
from pathlib import Path

ntdll = ctypes.WinDLL("ntdll")
advapi = ctypes.WinDLL("advapi32", use_last_error=True)
kernel = ctypes.WinDLL("kernel32", use_last_error=True)
STEPS = [("main", "] Main"), ("window", "window created and shown"), ("prefetched", "prefetch done"),
    ("navigation", "navigation start"), ("request", "request /index.html"), ("frame", "first frame drawn"),
    ("ready", "received Ready"), ("ui", "frame after the apply")]


def enable(name):
    token = wintypes.HANDLE()
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    assert advapi.OpenProcessToken(wintypes.HANDLE(kernel.GetCurrentProcess()), 0x28, ctypes.byref(token))
    luid = (wintypes.DWORD * 2)()
    assert advapi.LookupPrivilegeValueW(None, name, luid)
    privileges = (wintypes.DWORD * 4)(1, luid[0], luid[1], 2)
    advapi.AdjustTokenPrivileges(token, False, privileges, 0, None, None)
    print(name, ctypes.get_last_error())


def purge():
    for command in (2, 3, 4):
        value = ctypes.c_int(command)
        status = ntdll.NtSetSystemInformation(80, ctypes.byref(value), 4)
        if status:
            print(f"purge {command}: {status & 0xffffffff:#x}")


FLAGS = {
    "none": "",
    "cancelnav": "--enable-features=msWebView2CancelInitialNavigation",
    "inprocgpu": "--in-process-gpu",
    "nogpu": "--disable-gpu",
    "nosmart": "--disable-features=msSmartScreenProtection",
    "nav-gpu": "--enable-features=msWebView2CancelInitialNavigation --in-process-gpu",
    "nav-gpu-smart": "--enable-features=msWebView2CancelInitialNavigation --in-process-gpu "
        "--disable-features=msSmartScreenProtection --disable-background-networking --no-proxy-server",
}


def launch(executable, variant):
    timeline = Path(tempfile.mkdtemp()) / "timeline.txt"
    environment = dict(os.environ, PHOTINO_TIMELINE=str(timeline), PHOTINO_VARIANT="nonotify-noreload", PHOTINO_FLAGS=FLAGS[variant])
    last = "first frame drawn" if "bare" in variant else "frame after the apply"
    launched = time.time()
    process = subprocess.Popen([executable], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=environment)
    text = ""

    while time.time() - launched < 60 and last not in text:
        time.sleep(0.2)
        text = timeline.read_text(encoding="utf-8") if timeline.exists() else ""

    time.sleep(0.5)
    process.kill()
    process.wait()
    deadline = time.time() + 20

    while time.time() < deadline and b"msedgewebview2.exe" in subprocess.run(["tasklist", "/FI",
        "IMAGENAME eq msedgewebview2.exe"], capture_output=True).stdout:
        time.sleep(0.2)

    subprocess.run(["taskkill", "/F", "/IM", "msedgewebview2.exe"], capture_output=True)
    times = {}

    for name, step in STEPS:
        line = next((line for line in text.splitlines() if step in line), None)

        if line:
            offset = float(line.split()[0])
            start = float(re.search(r"process start (\d+)", line)[1])
            times[name] = round(start + offset - launched * 1000)

    return times


def main(executable, rounds, mode, variants):
    enable("SeProfileSingleProcessPrivilege")
    enable("SeIncreaseQuotaPrivilege")
    seen = {variant: [] for variant in variants}

    for variant in variants:
        print("first", variant, launch(executable, variant), flush=True)

    for round_number in range(rounds):
        for variant in variants:
            if mode == "cold":
                purge()
                time.sleep(1)

            times = launch(executable, variant)
            seen[variant].append(times)
            print(round_number, variant, times, flush=True)

    for variant, launches in seen.items():
        medians = {name: statistics.median([times[name] for times in launches if name in times] or [0])
            for name, _ in STEPS}
        print(f"MEDIAN {mode} {variant}: {medians}")


main(sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4:])
