# Usage: python drags.py <target> <version> <pages folder> <output folder> <count>
# Docks the panel Generation status at the left and at the bottom in turn, count times, and writes how many drags were
# lost and which events the page saw then. Fails when one was lost.
import json
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1] / "platform-tests")]

import systems
from driver.clock import Clock
from trial_page import Failed, TrialPage

INSET = 5


# Drags and counts.
def main():
    target, version, folder, output, count = sys.argv[1:6]
    clock = Clock()
    page = TrialPage(target, folder, version, "fresh=1", clock, systems.input_device(clock))
    lost = []

    try:
        page.open()

        for number in range(int(count)):
            state = page.state()
            left, top, width, height = state["dock"]
            tab = state["tabs"]["status"]
            to_left = number % 2 == 0
            end = (left + INSET, top + height / 2) if to_left else (left + width / 2, top + height - INSET)
            before = dict(state["events"])
            page.drag((tab[0] + tab[2] / 2, tab[1] + tab[3] / 2), end, steps=16)

            try:
                page.wait("the docked panel", lambda state: state["panels"]["status"]
                    and (state["panels"]["status"][3] > height * 0.8 if to_left
                        else state["panels"]["status"][2] > width * 0.8), 3)
            except Failed:
                lost.append({"drag": number, "events": {name: value - before.get(name, 0)
                    for name, value in page.state()["events"].items()}})
    finally:
        page.close()

    path = Path(output) / f"drags-{target}-{version}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(lost, indent=1), encoding="utf-8")
    print(f"{target} with {version}: {len(lost)} of {count} drags were lost: {lost}")

    if lost:
        raise SystemExit(1)


main()
