# The types that a property of Unreal Engine can have, for unreal_files.py.
from enum import Enum


# The type of a property without what it holds. The name is the word of CUE4Parse for the type, in capitals. The value
# is the number that stands for the type in a mapping file.
class PropertyKind(Enum):
    BYTE = 0
    BOOL = 1
    INT = 2
    FLOAT = 3
    OBJECT = 4
    NAME = 5
    ARRAY = 8
    STRUCT = 9
    STR = 10
    TEXT = 11
    SOFTOBJECT = 17
    MAP = 24
    ENUM = 26
