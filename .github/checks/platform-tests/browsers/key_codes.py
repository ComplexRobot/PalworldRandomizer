from driver.key import Key

# The codes that a browser gives the keys that type no character, the left and the right one of each modifier.
KEY_CODES = {
    Key.CONTROL: ("ControlLeft", "ControlRight"),
    Key.SHIFT: ("ShiftLeft", "ShiftRight"),
    Key.ALT: ("AltLeft", "AltRight"),
    Key.COMMAND: ("MetaLeft", "MetaRight"),
    Key.F10: ("F10",),
    Key.TAB: ("Tab",),
    Key.LEFT: ("ArrowLeft",),
    Key.RIGHT: ("ArrowRight",),
    Key.UP: ("ArrowUp",),
    Key.DOWN: ("ArrowDown",),
    Key.ESCAPE: ("Escape",),
    Key.ENTER: ("Enter",),
}

# The codes of the brackets on a US keyboard, which the runners have.
BRACKET_CODES = {"[": "BracketLeft", "]": "BracketRight"}


# The codes that a browser gives the key, a Key or the one character it types. Fails with ValueError for a character
# that is no Latin letter, digit or bracket.
def key_codes(key: Key | str) -> tuple[str, ...]:
    if isinstance(key, Key):
        return KEY_CODES[key]

    if key in BRACKET_CODES:
        return (BRACKET_CODES[key],)

    if not (key.isascii() and key.isalnum()):
        raise ValueError(f"no code is known for the key {key!r}")

    return (f"Digit{key}" if key.isdigit() else f"Key{key.upper()}",)
