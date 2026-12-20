# Runs git for the checks.
import subprocess


# Runs git with the arguments, with the data on its standard input, and returns what it printed. Raises
# CalledProcessError when git exits nonzero.
def git(*arguments, data=None):
    return subprocess.run(["git", *arguments], input=data, capture_output=True, check=True).stdout
