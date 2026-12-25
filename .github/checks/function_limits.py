# The limits of rust_size.py and python_rules.py for the size of a function.

# The number of lines above which a function fails, and the words of the report for such functions, which name the
# length to aim for.
MOST_LINES = 60
TOO_LONG = "functions to split into functions of about 50 lines"

# How many levels deep the blocks of a function may nest.
MOST_LEVELS = 3
