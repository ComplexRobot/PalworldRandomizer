# The categories of the Settings page and of the Randomizer Settings page and the dropdown of Setup as several files of
# the browser checks use them.
import json

from browser_app import IS_VISIBLE, SHOWN_PAGE, TOLERANCE
from cases.category_cases import LICENSES as LICENSES_CATEGORY, SETUP

# The titles of the categories of each of the two pages, in the order of its list.
SETTINGS_CATEGORIES = (SETUP, LICENSES_CATEGORY)
RANDOMIZER_CATEGORIES = ("Randomize", "Area Group Type", "Spawn Group Settings", "Probability", "Possible Pal Spawns",
    "Level Adjustment", "Individual Count Multiplier", "Additional Settings")

# The dropdown of the language on the page of the selected tab.
DROPDOWN = f"{SHOWN_PAGE}?.querySelector('.setup select')"

# The titles of the categories, each with what a screen reader tells of it, and the heading over what the main part
# shows, or its class when it has no heading of its own. A list that covers the main part leaves nothing of it to see.
CATEGORIES = f"""(page => [[...page.querySelectorAll('.category')]
    .map(category => [category.textContent, category.ariaCurrent]),
    [...page.querySelector('.main-part').children].filter({IS_VISIBLE})
        .map(content => content.querySelector(':scope > h2')?.textContent ?? content.className)])({SHOWN_PAGE})"""

# The labels of the dropdowns that show and are narrower than their chosen text needs.
CUT_DROPDOWNS = f"""[...document.querySelectorAll('select')]
    .filter({IS_VISIBLE}).filter(dropdown => {{
        const whole = dropdown.cloneNode();
        whole.append(new Option(dropdown.selectedOptions[0].text));
        whole.style.width = 'max-content';
        whole.style.maxWidth = 'none';
        dropdown.after(whole);
        const {{ width }} = whole.getBoundingClientRect();
        whole.remove();
        return width > dropdown.getBoundingClientRect().width + {TOLERANCE};
    }}).map(dropdown => dropdown.labels[0].textContent)"""


# What CATEGORIES gives while the category with the title shows. Those of the Settings page show under their class.
def categories_with(current):
    titles, content = ((RANDOMIZER_CATEGORIES, current) if current in RANDOMIZER_CATEGORIES
        else (SETTINGS_CATEGORIES, current.lower()))
    return [[[title, json.dumps(title == current)] for title in titles], [content]]


# Checks under the name that the list marks the category with the title and that the main part shows it.
def check_category(page, results, name, title):
    results.check_value(page, name, CATEGORIES, categories_with(title))


# The button of the category with the title in the list.
def category_button(title):
    return (f"[...{SHOWN_PAGE}.querySelectorAll('.category')]"
        f".find(category => category.textContent === {json.dumps(title)})")
