# The check that the short line of a resting border stands out in the colors of the app, for browser_subpath.py: in a
# border between two pages and in both borders between the parts of the docked one.
from browser_app import PLUS, page_button
from browser_contrast import contrast_of
from browser_docked_contents import pick
from browser_docked_tabs import DOCK_LEFT, LINE_CONTRAST, prepare
from browser_docking_together import ALL_BORDERS, WINDOW_SIZE
from browser_menu import tab_at
from browser_panel_parts import PAGE

# How many borders show.
COUNT = 3

# For each border the color of its line and that of what lies behind it, the nearest element around it that has a
# background, each as red, green and blue.
LINE_COLORS = f"""{ALL_BORDERS}.map(border => {{
    const colorOf = (part, pseudo) => getComputedStyle(part, pseudo).backgroundColor.match(/[0-9.]+/g).map(Number);
    let behind = border;

    while (colorOf(behind)[3] === 0) {{
        behind = behind.parentElement;
    }}

    return [colorOf(border, '::before'), colorOf(behind)];
}})"""


# Runs the check of this file on the page once the app runs.
def check_resting_borders(page, results):
    prepare(page)
    page.set_size(*WINDOW_SIZE)
    page.click_element(tab_at(0))
    page.click_element(page_button(PAGE))
    pick(page, 0, DOCK_LEFT)
    page.wait_for(f"{ALL_BORDERS}.length", COUNT)
    page.hover(page.area_of(PLUS).center)
    colors = page.value(LINE_COLORS)
    contrasts = [round(contrast_of(line, behind), 2) for line, behind in colors]
    page.save_screenshot("Resting-borders")
    results.check("Lines of the resting borders", min(contrasts) >= LINE_CONTRAST,
        f"the lines and what lies behind them are {colors}, with the contrasts {contrasts}")
