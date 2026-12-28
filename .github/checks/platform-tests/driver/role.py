from enum import Enum


# The role of a control, named as in ARIA. A driver reports every role it cannot map to one of these as OTHER.
class Role(Enum):
    DOCUMENT = "document"
    BUTTON = "button"
    TAB_LIST = "tablist"
    TAB = "tab"
    TEXT_BOX = "textbox"
    COMBO_BOX = "combobox"
    SEPARATOR = "separator"
    NUMBER_BOX = "spinbutton"
    SWITCH = "switch"
    OTHER = "other"
