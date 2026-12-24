# Usage: python -B .github/checks/python_rules_cases.py, in the job of the Python rules after the tracked text files are
# listed and with ruff from PyPI on the PYTHONPATH. Runs python_rules.py on the clean tree and once for each case, as
# planted_cases.py runs them. Each case adds code to the end of PYTHON_FILE, which the check only parses.
import python_rules
from planted_cases import Case, append, python_command, run_cases
from report import at_line

PYTHON_FILE = ".github/checks/writing.py"

# The code that passes, by the rule that allows it.
ALLOWED = {
    "Blocks below an empty line and first in their block": """\
# Shows the numbers.
def planted(numbers):
    for number in numbers:
        if number > 1:
            print(number)
        elif number:
            with open("planted") as file:
                print(file)

    # Tries it again.
    # A second line.
    while numbers:
        numbers.pop()

    match numbers:
        case []:
            try:
                print()
            finally:
                print()""",
    "A decorated function with a comment above the decorators": """\
# The planted value.
@first
@second
def planted():
    return 1""",
    "Names of classes with abbreviations in the right case": """\
# A part of the UI.
class UIPart:
    pass


# A tag.
class HtmlTag:
    pass""",
}

# The code that fails, with the reports that it gets by the line of the code, counted from 1.
FAULTS = {
    "An if without an empty line above it": ("""\
# Shows the number.
def planted(number):
    print(number)
    if number:
        print()""", {4: "if without an empty line above it"}),
    "A with below a comment without an empty line above it": ("""\
# Shows the file.
def planted(path):
    print(path)
    # Opens it.
    with open(path) as file:
        print(file)""", {5: "with without an empty line above it"}),
    "A loop without an empty line above it, outside a function": ("""\
print()
for number in range(2):
    print(number)""", {2: "for without an empty line above it"}),
    "A function and a method without a comment": ("""\
def planted():
    return 1


# A part.
class Planted:
    def shown(self):
        return 1""", {1: "planted without a comment above it", 7: "shown without a comment above it"}),
    "A decorated class with a comment below the decorator": ("""\
@first
# A part.
class Planted:
    pass""", {3: "Planted without a comment above it"}),
    "An abbreviation in capitals in the name of a class": ("""\
# A tag.
class HTMLTag:
    pass""", {2: "class HTMLTag holds an abbreviation in the wrong case"}),
    "An unused import": ("""\
import planted""", {1: "F401 `planted` imported but unused"}),
    "An unused variable": ("""\
# Counts.
def planted():
    count = 1""", {3: "F841 Local variable `count` is assigned to but never used"}),
    "An except that catches every error and passes": ("""\
try:
    print()
except Exception:
    pass""", {3: "BLE001 Do not catch blind exception: `Exception`"}),
    "A function in camelCase": ("""\
# Counts.
def countParts():
    return 1""", {2: "N802 Function name `countParts` should be lowercase"}),
}


# A case that adds the code to the end of PYTHON_FILE and gets the reports, each by its line in the code. It passes when
# it gets none.
def planted(name, code, reports):
    plant, numbers = append([PYTHON_FILE], f"\n\n{code}\n")
    above = numbers[PYTHON_FILE] - code.count("\n") - 1
    lines = [at_line(PYTHON_FILE, above + number, text) for number, text in reports.items()]
    return Case(name, not reports, [plant], lines or [python_rules.PASSED])


# The case of the clean tree and those of ALLOWED and FAULTS.
def cases():
    return [
        Case("Clean tree", True, [], [python_rules.PASSED]),
        *[planted(name, code, {}) for name, code in ALLOWED.items()],
        *[planted(name, code, reports) for name, (code, reports) in FAULTS.items()],
    ]


if __name__ == "__main__":
    run_cases("python-rules", python_command(python_rules), cases())
