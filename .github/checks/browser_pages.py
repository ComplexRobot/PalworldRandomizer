# The page of the selected tab and the toast of an error, as the browser checks use them.
from browser_app import SHOWN_PAGE

# The title of the toast of an error.
ERROR_TITLE = "Something went wrong"

# The element that scrolls the main part of the page of the selected tab: the page itself when it has no panels.
SCROLLER = f"(page => page.querySelector('.docked-part') ?? page)({SHOWN_PAGE})"
