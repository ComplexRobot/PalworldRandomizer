# The number as a page writes it, for the systems that give the value of a number box as a number: a whole one without a
# point, and another one with the digits that WebKit, which counts with 32 bits, tells right. It rounds a whole number
# above 16,777,216.
def number_text(number: float) -> str:
    return f"{number:.0f}" if number.is_integer() else f"{number:.7g}"
