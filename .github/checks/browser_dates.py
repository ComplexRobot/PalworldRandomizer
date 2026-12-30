# The message of a warning on the screen and a press on what lies out of sight, for the browser checks.
from browser_app import IS_INSIDE

# Whether the screen shows the whole open message of the warning.
MESSAGE_ON_SCREEN = f"{IS_INSIDE}(document.querySelector('.warning-message:popover-open'))"


# Scrolls the page to the element, and then clicks or taps it by the press.
def press_in_view(page, element, press):
    page.value(f"{element}.scrollIntoView({{ block: 'center' }})")
    press(element)
