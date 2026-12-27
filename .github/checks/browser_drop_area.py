# The highlighted area, which shows during the drag of a tab or of a panel where it goes, for the browser checks of
# both.
from browser_contrast import COMPUTED_COLOR

# The highlighted area, and whether no area is highlighted.
DROP_AREA = "document.querySelector('.drop-area')"
NO_AREA = f"{DROP_AREA} === null"

# The least width of the line around the area, in CSS pixels.
LEAST_LINE = 2

# Whether the line around the highlighted area has the color that the system gives the selection, how it is drawn, and
# whether it is wide enough to see.
HIGHLIGHT_LINE = f"""(({{ borderTopColor, borderTopStyle, borderTopWidth }}) => [
    borderTopColor === {COMPUTED_COLOR}('Highlight'), borderTopStyle,
    Number.parseFloat(borderTopWidth) >= {LEAST_LINE}])(getComputedStyle({DROP_AREA}))"""


# Checks under the name that the highlighted area has a line in a color of the system, as a contrast theme needs.
def check_highlight(page, results, name):
    results.check_value(page, name, HIGHLIGHT_LINE, [True, "solid", True])
