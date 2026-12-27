# The colors of the page as the checks of several files read them, the contrast between two of them, as WCAG 2.2 defines
# it, and the least that it asks of a line and of a text.

# The least contrasts of a line that tells something with what lies beside it and of a text with its background, by
# WCAG 2.2 at the level AA.
LINE_CONTRAST = 3
TEXT_CONTRAST = 4.5

# The function that gives the numbers in a color of a computed style: red, green and blue, and the opacity if the color
# has one.
NUMBERS_OF = "(color => color.match(/[0-9.]+/g).map(Number))"

# The function that gives a color of a style sheet in the way in which the browser gives it in a computed style.
COMPUTED_COLOR = """(color => {
    const probe = document.createElement('i');
    probe.style.color = color;
    document.body.append(probe);
    const { color: computed } = getComputedStyle(probe);
    probe.remove();
    return computed;
})"""


# The contrast between two opaque colors of red, green and blue from 0 to 255, as WCAG 2.2 defines it.
def contrast_of(first, second):
    darker, lighter = sorted((luminance_of(first), luminance_of(second)))
    return (lighter + 0.05) / (darker + 0.05)


# The relative luminance of the color, as WCAG 2.2 defines it.
def luminance_of(color):
    parts = [part / 255 for part in color]
    red, green, blue = [part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4 for part in parts]
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue
