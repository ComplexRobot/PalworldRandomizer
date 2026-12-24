from enum import Enum


# What a drag from a window of another program holds: the address of a file or of a page on the internet, or a text.
class DragKind(Enum):
    ADDRESS = "address"
    TEXT = "text"
