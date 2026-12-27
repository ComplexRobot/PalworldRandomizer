# The categories of the Settings page and the dropdown of Setup as several files of the browser checks use them.
import json

from browser_app import SHOWN_PAGE, TOLERANCE

# The titles of the categories in the order of their list, and that of the panel that holds the list.
SETUP = "Setup"
LICENSES_CATEGORY = "Licenses"
PANEL = "Categories"

# The dropdown of the language on the page of the selected tab.
DROPDOWN = f"{SHOWN_PAGE}?.querySelector('.setup select')"

# The titles of the categories, each with what a screen reader tells of it, and the class of what the main part shows. A
# list that covers the main part leaves nothing of it to see.
CATEGORIES = f"""(page => [[...page.querySelectorAll('.category')]
    .map(category => [category.textContent, category.ariaCurrent]),
    [...page.querySelector('.main-part').children]
        .filter(content => content.checkVisibility({{ visibilityProperty: true }}))
        .map(content => content.className)])({SHOWN_PAGE})"""

# The labels of the dropdowns that show and are narrower than their chosen text needs.
CUT_DROPDOWNS = f"""[...document.querySelectorAll('select')]
    .filter(dropdown => dropdown.checkVisibility({{ visibilityProperty: true }})).filter(dropdown => {{
        const whole = dropdown.cloneNode();
        whole.append(new Option(dropdown.selectedOptions[0].text));
        whole.style.width = 'max-content';
        whole.style.maxWidth = 'none';
        dropdown.after(whole);
        const {{ width }} = whole.getBoundingClientRect();
        whole.remove();
        return width > dropdown.getBoundingClientRect().width + {TOLERANCE};
    }}).map(dropdown => dropdown.labels[0].textContent)"""


# What CATEGORIES gives while the category with the title shows.
def categories_with(current):
    return [[[title, json.dumps(title == current)] for title in (SETUP, LICENSES_CATEGORY)], [current.lower()]]


# The button of the category with the title in the list.
def category_button(title):
    return (f"[...{SHOWN_PAGE}.querySelectorAll('.category')]"
        f".find(category => category.textContent === {json.dumps(title)})")
