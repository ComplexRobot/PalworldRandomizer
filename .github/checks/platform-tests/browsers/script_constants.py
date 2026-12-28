import re


# The value of the constant of the script, as the script writes it.
def constant(name: str, script: str) -> str:
    return re.search(f"const {name} = (.+);", script)[1]
