# Usage: python faults.py <target> <version> <pages folder> <output folder>
# Runs trial.py once with each planted fault and fails unless the checks that the fault breaks fail by name.
import json
import subprocess
import sys
from pathlib import Path

# The checks that each fault must fail, by the start of their names.
FAULTS = {
    "drag": ("drag docks at the left", "drag docks at the right", "drag docks at the top", "drag docks at the bottom",
        "drag docks beside", "drag docks as a tab", "drag onto a tab", "number field"),
    "persist": ("layout survives",),
    "keys": ("keyboard reaches", "keyboard docks", "keyboard hides", "keyboard drives", "editor shows"),
    "mixed": ("tree shows mixed", "second column"),
    "slow": ("tree scrolls", "search without"),
}


# Runs each fault and names each check that let its fault through.
def main():
    target, version, folder, output = sys.argv[1:5]
    missed = []

    for fault, names in FAULTS.items():
        print(f"::group::Fault {fault}", flush=True)
        subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("trial.py")), target, version, folder,
            output, fault], check=False)
        print("::endgroup::", flush=True)
        results = json.loads((Path(output) / f"{target}-{version}-{fault}" / "results.json").read_text("utf-8"))

        for name in names:
            found = [result["ok"] for check, result in results.items() if check.startswith(name)]
            print(f"{fault}: {name}: {'fails as it must' if found == [False] else f'MISSED {found}'}", flush=True)

            if found != [False]:
                missed.append(f"{fault}: {name}")

    if missed:
        raise SystemExit(f"These checks let a fault through: {missed}")


main()
