from driver.key import Key

# A key press as the simulated app and the simulated browser read it: the modifiers held and the key pressed.
type KeyPress = tuple[frozenset[Key], Key | str]
