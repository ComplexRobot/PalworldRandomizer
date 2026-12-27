from enum import Enum


# A key that types no character. ALT is the Option key on a Mac. A key that types a character is given as that one
# character as the key types it without Shift, such as "t", "1" or "]".
class Key(Enum):
    CONTROL = "Control"
    SHIFT = "Shift"
    ALT = "Alt"
    COMMAND = "Command"
    TAB = "Tab"
    LEFT = "Left"
    RIGHT = "Right"
    ESCAPE = "Escape"
    ENTER = "Enter"
    DOWN = "Down"
