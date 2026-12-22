# Usage: python start_times.py <pages folder> <output folder> <rounds>
# Starts each version of the trial page in the Photino window, in turn, and beside them the app of today when
# DESKTOP_APP names it, and writes the medians of the start and the memory to starts.json.
import json
import os
import re
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1] / "platform-tests")]

import systems
from driver.clock import Clock
from trial_page import HOST, TrialPage

VERSIONS = ("react-flex", "react-dockview", "preact-flex", "preact-dockview", "plain")
SETTLE_SECONDS = 3
SHOWN = re.compile(r"Phase UIShown (\d+)")
OPENED = re.compile(r"Phase PageOpened (\d+)")


# One start of a version: the times in milliseconds and the memory in megabytes.
def start(version, folder, clock):
    page = TrialPage(HOST, folder, version, "fresh=1", clock, None)

    try:
        state = page.wait("the usable page", lambda state: "usable" in state["marks"], 90)
        shown = (time.time() - page.started) * 1000
        clock.sleep(SETTLE_SECONDS)
        return {"page to usable": state["marks"]["usable"], "page to script": state["marks"]["script"],
            "process to usable": shown, "memory": page.memory(), "nodes": page.state()["nodes"]}
    finally:
        page.close()


# One start of the app of today.
def start_app(executable):
    output = Path(tempfile.mkdtemp()) / "output.txt"
    before = frozenset(process.pid for process in systems.web_kit_processes()) if systems.MAC else frozenset()
    started = time.time()

    with output.open("wb") as lines:
        process = subprocess.Popen([executable], stdout=lines, stderr=subprocess.STDOUT)

    try:
        while (shown := SHOWN.search(text := output.read_text(encoding="utf-8", errors="replace"))) is None:
            if time.time() - started > 90:
                raise SystemExit(f"The app of today showed no UI: {text}")

            time.sleep(0.05)

        time.sleep(SETTLE_SECONDS)
        opened = OPENED.search(text)
        return {"page to usable": int(shown[1]) - int(opened[1]) if opened else None,
            "process to usable": int(shown[1]) - started * 1000,
            "memory": systems.memory_of(systems.tree_of(process.pid, before))}
    finally:
        for running in systems.tree_of(process.pid, before):
            running.terminate()

        process.wait(20)
        time.sleep(1)


# Runs the rounds and writes the medians with every single value.
def main():
    folder, output, rounds = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3])
    clock = Clock()
    found = {}

    for number in range(rounds + 1):
        order = VERSIONS if number % 2 else VERSIONS[::-1]

        for version in order:
            found.setdefault(version, []).append(start(version, folder, clock))

        if "DESKTOP_APP" in os.environ:
            found.setdefault("app of today", []).append(start_app(os.environ["DESKTOP_APP"]))

    # The first round warms the files up and does not count.
    counted = {version: starts[1:] for version, starts in found.items()}
    medians = {version: {name: round(statistics.median(start[name] for start in starts)) for name in starts[0]
        if starts[0][name] is not None} for version, starts in counted.items()}
    output.mkdir(parents=True, exist_ok=True)
    (output / "starts.json").write_text(json.dumps({"medians": medians, "starts": counted}, indent=1), encoding="utf-8")
    print(json.dumps(medians, indent=1))


main()
