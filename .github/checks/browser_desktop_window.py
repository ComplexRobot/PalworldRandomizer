# The window of a desktop app, which the checks of the browser app imitate: they give the page the mark of the desktop
# app and the parts that this one draws for its window, which the style of the page then places.
from browser_app import APP_WINDOW

# The kinds of the window buttons: those of the system at the left, as on macOS, and those that the page draws at the
# right.
SYSTEM_BUTTONS = "System"
DRAWN_BUTTONS = "Drawn"
WINDOW_KINDS = (SYSTEM_BUTTONS, DRAWN_BUTTONS)

# The parts that the page draws for the window of a desktop app.
WINDOW_PARTS = "[...document.querySelectorAll('.window-buttons, .move-area')]"

# Marks the window with the kind of its buttons, as App.tsx does, and gives it the room behind them, the move area
# and, for DRAWN_BUTTONS, the three buttons, as WindowControls.tsx does.
SHOW_WINDOW = f"""(kind => {{
    const owner = {APP_WINDOW};
    const add = (parent, name) => {{
        const part = document.createElement('div');
        part.className = name;
        parent.append(part);
        return part;
    }};
    {WINDOW_PARTS}.forEach(part => {{ part.remove(); }});
    owner.dataset.windowButtons = kind;

    if (owner.querySelector('.window-button-room') === null) {{
        add(owner, 'window-button-room');
    }}

    if (kind === '{DRAWN_BUTTONS}') {{
        const buttons = add(owner, 'window-buttons');
        [1, 2, 3].forEach(() => {{ add(buttons, 'window-button'); }});
    }}

    add(owner, 'move-area');
}})"""


# Makes the page look like the window of a desktop app with buttons of the kind.
def show_window(page, kind):
    page.value(f"{SHOW_WINDOW}('{kind}')")
