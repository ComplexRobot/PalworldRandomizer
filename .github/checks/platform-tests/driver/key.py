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
    UP = "Up"
    DOWN = "Down"
    ENTER = "Enter"
    ESCAPE = "Escape"
    HOME = "Home"
    END = "End"
    F6 = "F6"
    F8 = "F8"
    F10 = "F10"
