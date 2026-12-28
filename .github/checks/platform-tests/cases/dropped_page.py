from pathlib import Path

# The page that a user drops. A browser that the app does not stop opens it.
DROPPED_PAGE = "Dropped.html"
CONTENT = "<!DOCTYPE html><title>Dropped</title><p>Dropped</p>"


# Writes the page into the folder and returns its path.
def write_dropped_page(folder: str) -> Path:
    page = Path(folder).resolve() / DROPPED_PAGE
    page.write_text(CONTENT)
    return page
