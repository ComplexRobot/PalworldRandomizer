# The categories of the Settings page and of the Randomizer Settings page and the dropdown of Setup as several files of
# the browser checks use them.
import json

from browser_app import IS_VISIBLE, SHOWN_PAGE, TOLERANCE
from cases.category_cases import LICENSES as LICENSES_CATEGORY, SETUP
from cases.randomizer_cases import ADDITIONAL_SETTINGS, LEVEL_ADJUSTMENT, PROBABILITY

# The titles of the categories of each of the two pages, in the order of its list.
SETTINGS_CATEGORIES = (SETUP, LICENSES_CATEGORY)
RANDOMIZER_CATEGORIES = ("Area Selections", "Area Group Type", "Spawn Group Settings", PROBABILITY,
    "Possible Pal Spawns", LEVEL_ADJUSTMENT, "Individual Count Multiplier", ADDITIONAL_SETTINGS)

# The dropdown of the language on the page of the selected tab.
DROPDOWN = f"{SHOWN_PAGE}?.querySelector('.setup select')"

# The titles of the categories, each with what a screen reader tells of it, and the heading over what the main part
# shows, or its class when it has no heading of its own. A list that covers the main part leaves nothing of it to see.
CATEGORIES = f"""(page => [[...page.querySelectorAll('.category')]
    .map(category => [category.textContent, category.ariaCurrent]),
    [...page.querySelectorAll('.main-part > :not([hidden]) > *')].filter({IS_VISIBLE})
        .map(content => content.querySelector(':scope > h2')?.textContent ?? content.className)])({SHOWN_PAGE})"""

# Each choice of the dropdowns that show that would be cut once it is chosen, after the label of its dropdown. A copy of
# the dropdown measures it, and keeps the values of the options, by which RandomizerSettingsPage.css finds the longest
# one.
CUT_DROPDOWNS = f"""[...document.querySelectorAll('select')]
    .filter({IS_VISIBLE}).flatMap(dropdown => {{
        const {{ width: room }} = dropdown.getBoundingClientRect();
        const whole = dropdown.cloneNode(true);
        whole.style.width = 'max-content';
        whole.style.maxWidth = 'none';
        dropdown.after(whole);
        const cut = [...dropdown.options].filter(({{ text }}) => {{
            [...whole.options].forEach(option => {{ option.text = text; }});
            return whole.getBoundingClientRect().width > room + {TOLERANCE};
        }});
        whole.remove();
        return cut.map(({{ text }}) => `${{dropdown.ariaLabel ?? dropdown.labels[0].textContent}}: ${{text}}`);
    }})"""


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
