from collections.abc import Callable, Iterator
from contextlib import contextmanager

from driver.clock import Clock
from driver.picture import Color
from driver.synchronizer import wait_until
from windows import win32

# The contrast theme that the tests choose, by the name that Windows gives it, and the flags of the setting while it is
# on.
THEME = "High Contrast Black"
THEME_ON = win32.CONTRAST_ON | win32.CONTRAST_AVAILABLE

LIMIT_SECONDS = 20


# Turns the contrast theme on for the time of the block, which gets the color that the theme gives what is chosen. The
# theme belongs to the whole machine, so this turns it off again also when the block fails. Windows then keeps only the
# name of the theme in its setting.
@contextmanager
def contrast_theme(clock: Clock) -> Iterator[Color]:
    flags, theme = win32.contrast_setting()
    usual = win32.system_color(win32.HIGHLIGHT)

    try:
        yield _change_theme(clock, THEME_ON, THEME, "another color than before", lambda color: color != usual)
    finally:
        _change_theme(clock, flags, theme, f"the color {usual}", lambda color: color == usual)


# Gives the setting the flags and the theme, and waits until Windows has the flags and draws what is chosen in a color
# that accept takes, which expected puts into words. Windows changes its colors seconds after its flags. Returns the
# color.
def _change_theme(clock: Clock, flags: int, theme: str, expected: str, accept: Callable[[Color], bool]) -> Color:
    win32.request_contrast(flags, theme)
    _, color = wait_until(clock, "change the contrast theme of Windows", f"the flags {flags:#x} and {expected}",
        lambda: (win32.contrast_setting()[0], win32.system_color(win32.HIGHLIGHT)),
        lambda state: state[0] == flags and accept(state[1]), LIMIT_SECONDS)
    return color
