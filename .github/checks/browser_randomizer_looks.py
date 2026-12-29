# What the Randomizer Settings page draws of its texts, switches, options and bars, as the checks of its colors read it:
# the color of each with the color behind it and whether it belongs to something disabled.
from typing import NamedTuple

from browser_app import IS_VISIBLE, TEXTS_OF
from browser_contrast import NUMBERS_OF
from browser_randomizer_parts import CATEGORY, CONTROLS, IS_SWITCH_OR_OPTION, NAME_OF, SYMBOL_SELECTOR, WEIGHTS

# The function that gives the element and all around it, from the inside out.
LAYERS_OF = """(function layersOf(element) {
    return element === null ? [] : [element, ...layersOf(element.parentElement)];
})"""

# The function that gives the red, green and blue that show where the color lies on the background of the element and of
# all around it. A contrast theme can have colors that let some of what is behind them through.
SHOWN_COLOR = f"""((color, element) => {{
    const layers = [color, ...{LAYERS_OF}(element).map(part => getComputedStyle(part).backgroundColor)]
        .map({NUMBERS_OF});
    const laidOn = (behind, [red, green, blue, opacity = 1]) =>
        [red, green, blue].map((part, place) => part * opacity + behind[place] * (1 - opacity));
    return layers.reduceRight(laidOn, [255, 255, 255]).map(Math.round);
}})"""

# The color for which SHOWN_COLOR gives what lies behind it.
TRANSPARENT = "rgba(0, 0, 0, 0)"

# The function that tells whether the page marks the row, or the part of it, that holds the element as disabled.
IS_DISABLED = "(element => element.closest('[data-disabled]')?.dataset.disabled === 'true')"

# The function that gives how much of the element shows through its opacity and that of all around it, from 0 to 1.
OPACITY_OF = f"""(element => {LAYERS_OF}(element)
    .reduce((opacity, part) => opacity * Number(getComputedStyle(part).opacity), 1))"""

# Each text of the category as _TextLook holds it: the names, the descriptions, the captions, the units, and the
# values in the number boxes and dropdowns. The symbol of a cut description counts as a text too.
TEXT_LOOKS = f"""(() => {{
    const shownColor = {SHOWN_COLOR};
    const lookOf = (text, owner, isDisabled) => {{
        const {{ color, backgroundColor: behind }} = getComputedStyle(owner);
        return [text, isDisabled, owner.matches('{SYMBOL_SELECTOR} *'), shownColor(color, owner),
            shownColor(behind, owner.parentElement), {OPACITY_OF}(owner)];
    }};
    const values = {CONTROLS}.filter(control => !{IS_SWITCH_OR_OPTION}(control))
        .map(control => lookOf(control.selectedOptions?.[0].text ?? control.value, control, control.disabled));
    const texts = {TEXTS_OF}({CATEGORY})
        .filter(({{ parentElement: owner }}) => owner.closest('h2, select') === null && {IS_VISIBLE}(owner))
        .map(({{ data, parentElement: owner }}) => lookOf(data, owner, {IS_DISABLED}(owner)));
    const symbols = [...{CATEGORY}.querySelectorAll('{SYMBOL_SELECTOR} > svg')]
        .map(symbol => lookOf(symbol.closest('button').ariaLabel, symbol, {IS_DISABLED}(symbol)));
    return [...values, ...texts, ...symbols];
}})()"""

# The kinds of the controls that are on or off, and each of the category as _StateLook holds it.
SWITCH = "switch"
OPTION = "option"
STATE_LOOKS = f"""(() => {{
    const shownColor = {SHOWN_COLOR};
    return {CONTROLS}.filter({IS_SWITCH_OR_OPTION}).map(control => {{
        const isSwitch = control.type === 'checkbox';
        const [whole, inner] = [getComputedStyle(control), getComputedStyle(control, '::before')];
        const drawn = isSwitch ? whole : inner;
        return [isSwitch ? '{SWITCH}' : '{OPTION}', {NAME_OF}(control), control.checked, control.disabled,
            ...[drawn.borderTopColor, drawn.backgroundColor, inner.backgroundColor, '{TRANSPARENT}']
                .map(color => shownColor(color, control.parentElement))];
    }});
}})()"""

# Each bar of the rarity weights as _BarLook holds it.
BAR_LOOKS = f"""[...{CATEGORY}.querySelectorAll('.weight-bar > div')].map(bar => [{IS_DISABLED}(bar),
    ...[bar, bar.parentElement].map(part =>
        {SHOWN_COLOR}(getComputedStyle(part).backgroundColor, part.parentElement)),
    bar.clientWidth > 0 && bar.clientHeight > 0])"""

# How many bars the weights have at first.
BAR_COUNT = len(WEIGHTS)


# A text: whether its row or its control is disabled, whether it is the symbol of a cut description, its color, the
# color behind it and its opacity.
class _TextLook(NamedTuple):
    text: str
    is_disabled: bool
    is_symbol: bool
    color: tuple[float, ...]
    behind: tuple[float, ...]
    opacity: float


# A switch or an option: whether it is on, whether it is disabled, and the colors of its line, of what fills it, of the
# thumb of a switch or again of the filling of an option, and of the page behind it.
class _StateLook(NamedTuple):
    kind: str
    name: str
    is_on: bool
    is_disabled: bool
    line: tuple[float, ...]
    filling: tuple[float, ...]
    thumb: tuple[float, ...]
    behind: tuple[float, ...]


# A bar: whether it is disabled, its color and that of its track, and whether it has an area.
class _BarLook(NamedTuple):
    is_disabled: bool
    color: tuple[float, ...]
    track: tuple[float, ...]
    has_area: bool


# The parts of a look that the page gives, each color among them as a tuple.
def read_only(look):
    return [tuple(part) if isinstance(part, list) else part for part in look]


# The texts of the open category.
def texts_of(page):
    return [_TextLook(*read_only(look)) for look in page.value(TEXT_LOOKS)]


# The switches and options of the open category.
def states_of(page):
    return [_StateLook(*read_only(look)) for look in page.value(STATE_LOOKS)]


# The bars of the open category.
def bars_of(page):
    return [_BarLook(*read_only(look)) for look in page.value(BAR_LOOKS)]
