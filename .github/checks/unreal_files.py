# Writes a package with one object and a mapping file (.usmap) of Unreal Engine 5.1 for made_up_game_files.py, as
# CUE4Parse reads them. The packages keep the values of their properties without names, as those of the game do, and the
# mapping file tells the names and the types.
import struct
from typing import NamedTuple

from property_kind import PropertyKind

MAPPINGS_MARK = 0x30C4
MAPPINGS_VERSION = 3
PACKAGE_MARK = 0x9E2A83C1
PACKAGE_VERSION = -8
# Cooked, with properties that have no names, and without the data of the editor.
PACKAGE_FLAGS = 0x80002200
# The bits of the header before the values of an object: the number of the values starts at the bit COUNT_SHIFT.
COUNT_SHIFT = 9
LAST_PART = 0x100
HAS_ZEROS = 0x80
# The pixel format of the icons, in which 16 bytes hold a tile of 4 times 4 pixels.
PIXEL_FORMAT = "PF_DXT5"
TILE_SIDE = 4
# Whether the bytes of a picture stand in the package or in a file beside it.
INLINE_DATA = 0x40
SEPARATE_DATA = 0x100
# The fields in the first part of a package from the place of the dependencies to that of the objects to load before,
# which are all zero or empty. Among them are the ID of the package, the versions of the engine and the compression.
EMPTY_SUMMARY_FIELDS = bytes(112)
# The fields of the entry of an object after the place of its content, all zero: the flags that tell where the engine
# loads the object, and the dependencies.
EMPTY_EXPORT_FIELDS = bytes(52)


# The type of a property. The part "of" is the type of the items of an array, the types of the keys and the values of a
# map, or the name of a struct or an enum.
class Type(NamedTuple):
    kind: PropertyKind
    of: object = None


# The bytes of whole numbers of 32 bits.
def numbers(*values):
    return struct.pack(f"<{len(values)}i", *values)


# The bytes of a text: its length with the zero that ends it, and its characters. A text with a character outside ASCII
# takes two bytes for each unit of UTF-16 and gives its length in these units as a negative number.
def text(value):
    if value.isascii():
        content = value.encode("ascii") + b"\0"
        return numbers(len(content)) + content

    content = f"{value}\0".encode("utf-16-le")
    return numbers(-(len(content) // 2)) + content


# The list of names of a file, whose other parts name each by its place in the list.
class _Names:
    # Starts without a name. The dict holds the place of each name, in the order of the list.
    def __init__(self):
        self.texts = {}

    # The place of the name, which joins the list when it is new.
    def place(self, name):
        return self.texts.setdefault(name, len(self.texts))


# The header before the values of an object, which tells for each value whether it is zero and therefore left out.
def values_header(zeros):
    count = len(zeros)

    if not any(zeros):
        return struct.pack("<H", count << COUNT_SHIFT | LAST_PART)

    mask = sum(1 << place for place, zero in enumerate(zeros) if zero)
    size = 1 if count <= 8 else 2 if count <= 16 else (count + 31) // 32 * 4
    return struct.pack("<H", count << COUNT_SHIFT | LAST_PART | HAS_ZEROS) + mask.to_bytes(size, "little")


# A package with one object. The structs give the type of each property by the name of its struct or class.
class _Package:
    # Starts with the import of the script package that holds every class and struct.
    def __init__(self, structs):
        self._structs = structs
        self._names = _Names()
        self._imports = []
        self.imported("Package", "/Script/MadeUp", 0)

    # The bytes of a name.
    def name(self, value):
        return numbers(self._names.place(value), 0)

    # Imports the object of the class and returns its number, which is negative. The outer is the number of the import
    # that holds it.
    def imported(self, class_name, name, outer=-1):
        self._imports.append(self.name("/Script/CoreUObject") + self.name(class_name) + numbers(outer) + self.name(name)
            + numbers(0))
        return -len(self._imports)

    # Imports the texture at the path of an object and returns its number.
    def texture(self, path):
        package, name = path.split(".")
        return self.imported("Texture2D", name, self.imported("Package", package, 0))

    # The bytes of the values of a struct or class, which a dict gives by their names. A value that it lacks is zero.
    # None in place of the dict leaves out every value, so that a reader finds none of the properties.
    def values(self, struct_name, given):
        if given is None:
            return values_header([])

        properties = self._structs[struct_name]
        present = [(value_type, given[name]) for name, value_type in properties.items() if name in given]
        return values_header([name not in given for name in properties]) + b"".join(
            self.value(value_type, value) for value_type, value in present)

    # The bytes of a value of the type. An object is the number of its import or the path of a texture. The value of an
    # enum is its place, or its name in a map, where a package keeps the name.
    def value(self, value_type, value):
        match value_type.kind:
            case PropertyKind.ENUM if isinstance(value, str):
                return self.name(value)
            case PropertyKind.BOOL | PropertyKind.ENUM:
                return struct.pack("<B", value)
            case PropertyKind.OBJECT if isinstance(value, str):
                return numbers(self.texture(value))
            case PropertyKind.INT | PropertyKind.OBJECT:
                return numbers(value)
            case PropertyKind.FLOAT:
                return struct.pack("<f", value)
            case PropertyKind.NAME:
                return self.name(value)
            case PropertyKind.TEXT:
                return bytes(5) + text("") + text(value) + text(value)
            case PropertyKind.SOFTOBJECT:
                return b"".join(self.name(part) for part in value.split(".")) + numbers(0)
            case PropertyKind.STRUCT:
                return self.values(value_type.of, value)
            case PropertyKind.ARRAY:
                return numbers(len(value)) + b"".join(self.value(value_type.of, item) for item in value)
            case PropertyKind.MAP:
                return numbers(0, len(value)) + b"".join(self.value(part_type, part)
                    for item in value.items() for part_type, part in zip(value_type.of, item, strict=True))

        raise ValueError(f"unreal_files.py writes no value of the type {value_type.kind.name}.")

    # The bytes of the package with the object of the class, whose content is the bytes.
    def content(self, class_name, object_name, content):
        class_number = self.imported("Class", class_name)
        object_name = self.name(object_name)
        names = b"".join(text(name) + bytes(4) for name in self._names.texts)
        imports = b"".join(self._imports)
        name_start = len(self.summary(0, 0, 0, 0))
        import_start = name_start + len(names)
        export_start = import_start + len(imports)
        export_end = export_start + len(self.export(class_number, object_name, 0, 0))
        return (self.summary(name_start, import_start, export_start, export_end) + names + imports
            + self.export(class_number, object_name, len(content), export_end) + content)

    # The first part of the package, which tells where the names, the imports and the object start and where the header
    # ends. The version numbers are zero, for which CUE4Parse takes those of the engine that the app names.
    def summary(self, name_start, import_start, export_start, header_end):
        name_count = len(self._names.texts)
        return (struct.pack("<I", PACKAGE_MARK) + numbers(PACKAGE_VERSION, 0, 0, 0, 0, 0, header_end, 0)
            + struct.pack("<I", PACKAGE_FLAGS)
            + numbers(name_count, name_start, 0, 0, 0, 0, 1, export_start, len(self._imports), import_start)
            + EMPTY_SUMMARY_FIELDS + numbers(name_count) + bytes(8))

    # The entry of the object in the package, with the length and the start of its content.
    @staticmethod
    def export(class_number, object_name, length, start):
        return (numbers(class_number, 0, 0, 0) + object_name + numbers(0) + struct.pack("<2q", length, start)
            + EMPTY_EXPORT_FIELDS)


# The bytes of a package with a data table, whose rows a dict gives by their names.
def table(structs, name, row_struct, rows):
    package = _Package(structs)
    content = package.values("DataTable", {"RowStruct": package.imported("ScriptStruct", row_struct)})
    content += numbers(0, len(rows))
    content += b"".join(package.name(row) + package.values(row_struct, given) for row, given in rows.items())
    return package.content("DataTable", name, content)


# The bytes of a package with the default object of a blueprint's class, which has the values.
def blueprint(structs, class_name, given):
    package = _Package(structs)
    return package.content(class_name, f"Default__{class_name}", package.values(class_name, given) + numbers(0))


# The bytes in a package for one square picture of a texture. The content of a picture with SEPARATE_DATA is left out.
def picture(place, content, side):
    inline = content if place == INLINE_DATA else b""
    return struct.pack("<IiIq", place, len(content), len(content), 0) + inline + numbers(side, side, 1)


# The bytes of a package with a texture, whose pixels all have the color of 16 bits, and the bytes of the file with the
# ending .ubulk beside it. That file holds the larger picture of the texture, and the package holds the smaller one, to
# which CUE4Parse turns without an error when it cannot read the larger one. With an empty edge, only the first quarter
# of the larger picture shows, and the rest is transparent.
def texture(name, color, has_empty_edge=False):
    package = _Package({})
    tile = b"\xff\xff" + bytes(6) + struct.pack("<2H", color, color) + bytes(4)
    larger = tile + 3 * (bytes(len(tile)) if has_empty_edge else tile)
    side = 2 * TILE_SIDE
    pixels = bytes(16) + numbers(side, side, 1) + text(PIXEL_FORMAT) + numbers(0, 2)
    pixels += picture(SEPARATE_DATA, larger, side) + picture(INLINE_DATA, tile, TILE_SIDE) + numbers(0)
    content = values_header([]) + numbers(0) + b"\1\0\1\0" + numbers(1) + package.name(PIXEL_FORMAT)
    content += struct.pack("<q", len(pixels) + 8) + pixels + package.name("None")
    return package.content("Texture2D", name, content), larger


# The bytes of a type in a mapping file.
def type_bytes(names, value_type):
    number = bytes([value_type.kind.value])

    match value_type.kind:
        case PropertyKind.ARRAY:
            return number + type_bytes(names, value_type.of)
        case PropertyKind.MAP:
            return number + b"".join(type_bytes(names, part_type) for part_type in value_type.of)
        case PropertyKind.STRUCT:
            return number + numbers(names.place(value_type.of))
        case PropertyKind.ENUM:
            return number + type_bytes(names, Type(PropertyKind.BYTE)) + numbers(names.place(value_type.of))

    return number


# The bytes of an enum in a mapping file, with the names of its choices.
def enum_bytes(names, name, choices):
    return (numbers(names.place(name)) + struct.pack("<H", len(choices))
        + numbers(*(names.place(choice) for choice in choices)))


# The bytes of a struct in a mapping file, whose properties a dict gives as types by their names.
def struct_bytes(names, name, properties):
    return (numbers(names.place(name), -1) + struct.pack("<2H", len(properties), len(properties))
        + b"".join(struct.pack("<HBi", place, 1, names.place(property_name)) + type_bytes(names, value_type)
            for place, (property_name, value_type) in enumerate(properties.items())))


# The bytes of a mapping file with the structs, each a dict of types by the names of the properties, and the enums,
# each a list of names.
def mappings(structs, enums):
    names = _Names()
    content = numbers(len(enums)) + b"".join(enum_bytes(names, name, choices) for name, choices in enums.items())
    content += numbers(len(structs))
    content += b"".join(struct_bytes(names, name, properties) for name, properties in structs.items())
    listed = b"".join(struct.pack("<H", len(name)) + name.encode("ascii") for name in names.texts)
    content = numbers(len(names.texts)) + listed + content
    return struct.pack("<HBiB2I", MAPPINGS_MARK, MAPPINGS_VERSION, 0, 0, len(content), len(content)) + content
