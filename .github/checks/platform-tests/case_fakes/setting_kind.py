from enum import Enum, auto


# What a user does with the control of a setting.
class SettingKind(Enum):
    NUMBER = auto()
    SWITCH = auto()
    OPTION = auto()
    DROPDOWN = auto()
