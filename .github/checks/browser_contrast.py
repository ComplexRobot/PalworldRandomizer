# The contrast between two colors, as WCAG 2.2 defines it, and the least that it asks of a line.

# The least contrast of a line that tells something with what lies beside it, by WCAG 2.2 at the level AA.
LINE_CONTRAST = 3


# The contrast between two opaque colors of red, green and blue from 0 to 255, as WCAG 2.2 defines it.
def contrast_of(first, second):
    darker, lighter = sorted((luminance_of(first), luminance_of(second)))
    return (lighter + 0.05) / (darker + 0.05)


# The relative luminance of the color, as WCAG 2.2 defines it.
def luminance_of(color):
    parts = [part / 255 for part in color]
    red, green, blue = [part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4 for part in parts]
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue
