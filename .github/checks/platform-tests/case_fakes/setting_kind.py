from enum import Enum, auto


# What a user does with the control of a setting, or with the link of its description.
class SettingKind(Enum):
    NUMBER = auto()
    SWITCH = auto()
    OPTION = auto()
    DROPDOWN = auto()
    LINK = auto()
