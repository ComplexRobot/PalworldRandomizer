from enum import Enum


# A key that types no character. ALT is the Option key on a Mac. A key that types a character is given as that one
# character as the key types it without Shift, such as "t", "1" or "]".
class Key(Enum):
    CONTROL = "Control"
    SHIFT = "Shift"
    ALT = "Alt"
    COMMAND = "Command"
    F10 = "F10"
    TAB = "Tab"
    LEFT = "Left"
    RIGHT = "Right"
    UP = "Up"
    DOWN = "Down"
    ESCAPE = "Escape"
    ENTER = "Enter"
