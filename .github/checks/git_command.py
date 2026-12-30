# Runs git for the checks, and reads what it prints about attributes.
import subprocess

from text_files import ENCODING, NUL

# The value of an attribute that a line gives a file by its name alone.
SET = "set"


# Runs git with the arguments, with the data on its standard input and in the environment, if any, and returns the ended
# process with what it printed. Raises CalledProcessError when git exits nonzero.
def git_run(*arguments, data=None, environment=None):
    return subprocess.run(["git", *arguments], input=data, capture_output=True, check=True, env=environment)


# Runs git with the arguments, with the data on its standard input, and returns what it printed. Raises
# CalledProcessError when git exits nonzero.
def git(*arguments, data=None):
    return git_run(*arguments, data=data).stdout


# Each path, attribute and value in what git check-attr printed with -z.
def attribute_values(output):
    fields = output.decode(ENCODING).split(NUL)
    return zip(fields[::3], fields[1::3], fields[2::3])
