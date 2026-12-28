# What the Randomizer Settings page draws of its texts, switches, options and bars, as the checks of its colors read it:
# the color of each with the color behind it and whether it belongs to something disabled.
from typing import NamedTuple

from browser_app import IS_VISIBLE
from browser_contrast import NUMBERS_OF
from browser_randomizer_parts import CATEGORY, CONTROLS, NAME_OF

# The function that gives the red, green and blue that show where the color lies on the background of the element and of
# all around it. A contrast theme can have colors that let some of what is behind them through.
SHOWN_COLOR = f"""((color, element) => {{
    const layers = [{NUMBERS_OF}(color)];

    for (let part = element; part !== null; part = part.parentElement) {{
        layers.push({NUMBERS_OF}(getComputedStyle(part).backgroundColor));
    }}

    const laidOn = (behind, [red, green, blue, opacity = 1]) =>
        [red, green, blue].map((part, place) => part * opacity + behind[place] * (1 - opacity));
    return layers.reduceRight(laidOn, [255, 255, 255]).map(Math.round);
}})"""

# The function that tells whether the page marks the row, or the part of it, that holds the element as disabled.
IS_DISABLED = "(element => element.closest('[data-disabled]')?.dataset.disabled === 'true')"

# The function that gives how much of the element shows through its opacity and that of all around it, from 0 to 1.
OPACITY_OF = """(element => {
    let opacity = 1;

    for (let part = element; part !== null; part = part.parentElement) {
        opacity *= Number(getComputedStyle(part).opacity);
    }

    return opacity;
})"""

# Each text of the category as TextLook holds it: the names, the descriptions, the captions, the units, and the values
# in the number boxes and dropdowns.
TEXT_LOOKS = f"""(() => {{
    const shownColor = {SHOWN_COLOR};
    const lookOf = (text, owner, isDisabled) => {{
        const {{ color, backgroundColor: behind }} = getComputedStyle(owner);
        return [text, isDisabled, shownColor(color, owner), shownColor(behind, owner.parentElement),
            {OPACITY_OF}(owner)];
    }};
    const looks = {CONTROLS}.filter(control => !['checkbox', 'radio'].includes(control.type))
        .map(control => lookOf(control.selectedOptions?.[0].text ?? control.value, control, control.disabled));
    const texts = document.createTreeWalker({CATEGORY}, NodeFilter.SHOW_TEXT);

    while (texts.nextNode()) {{
        const {{ data, parentElement: owner }} = texts.currentNode;

        if (owner.closest('h2, select') === null && {IS_VISIBLE}(owner)) {{
            looks.push(lookOf(data, owner, {IS_DISABLED}(owner)));
        }}
    }}

    return looks;
}})()"""

# The kinds of the controls that are on or off, and each of the category as StateLook holds it.
SWITCH = "switch"
OPTION = "option"
STATE_LOOKS = f"""(() => {{
    const shownColor = {SHOWN_COLOR};
    return {CONTROLS}.filter(control => ['checkbox', 'radio'].includes(control.type)).map(control => {{
        const isSwitch = control.type === 'checkbox';
        const [whole, inner] = [getComputedStyle(control), getComputedStyle(control, '::before')];
        const drawn = isSwitch ? whole : inner;
        return [isSwitch ? '{SWITCH}' : '{OPTION}', {NAME_OF}(control), control.checked, control.disabled,
            ...[drawn.borderTopColor, drawn.backgroundColor, inner.backgroundColor, 'rgba(0, 0, 0, 0)']
                .map(color => shownColor(color, control.parentElement))];
    }});
}})()"""

# Each bar of the rarity weights as BarLook holds it.
BAR_LOOKS = f"""[...{CATEGORY}.querySelectorAll('.weight-bar > div')].map(bar => [{IS_DISABLED}(bar),
    ...[bar, bar.parentElement].map(part =>
        {SHOWN_COLOR}(getComputedStyle(part).backgroundColor, part.parentElement)),
    bar.clientWidth > 0 && bar.clientHeight > 0])"""

# How many bars the weights have at first, one for each rarity.
BAR_COUNT = 11


# A text: whether it is disabled, its color, the color behind it and its opacity.
class TextLook(NamedTuple):
    text: str
    is_disabled: bool
    color: list[float]
    behind: list[float]
    opacity: float


# A switch or an option: whether it is on, whether it is disabled, and the colors of its line, of what fills it, of the
# thumb of a switch or again of the filling of an option, and of the page behind it.
class StateLook(NamedTuple):
    kind: str
    name: str
    is_on: bool
    is_disabled: bool
    line: list[float]
    filling: list[float]
    thumb: list[float]
    behind: list[float]


# A bar: whether it is disabled, its color and that of its track, and whether it has an area.
class BarLook(NamedTuple):
    is_disabled: bool
    color: list[float]
    track: list[float]
    has_area: bool


# The texts of the open category.
def texts_of(page):
    return [TextLook(*look) for look in page.value(TEXT_LOOKS)]


# The switches and options of the open category.
def states_of(page):
    return [StateLook(*look) for look in page.value(STATE_LOOKS)]


# The bars of the open category.
def bars_of(page):
    return [BarLook(*look) for look in page.value(BAR_LOOKS)]
