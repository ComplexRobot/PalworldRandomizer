# Writes the formats of Unreal Engine 5.1 that made_up_game_files.py needs, as CUE4Parse reads them: a package with one
# object, an archive (.pak) and a mapping file (.usmap). An archive holds packages under their paths. The packages keep
# the values of their properties without names, as those of the game do, and the mapping file tells the names and the
# types. An archive can hold a file compressed, but no code here compresses one. The hashes in an archive are zeros,
# because CUE4Parse checks none.
import struct
from typing import NamedTuple

# The number that stands for each type of a property in a mapping file.
TYPE_NUMBERS = {"Byte": 0, "Bool": 1, "Int": 2, "Float": 3, "Object": 4, "Name": 5, "Array": 8, "Struct": 9, "Str": 10,
    "Text": 11, "SoftObject": 17, "Enum": 26}

MAPPINGS_MARK = 0x30C4
MAPPINGS_VERSION = 3
PACKAGE_MARK = 0x9E2A83C1
PACKAGE_VERSION = -8
# Cooked, with properties that have no names, and without the data of the editor.
PACKAGE_FLAGS = 0x80002200
ARCHIVE_MARK = 0x5A6F12E1
ARCHIVE_VERSION = 11
# An entry whose offset and size take 32 bits each and that is not compressed.
SMALL_ENTRY = 0xE0000000
# The same for an entry that is compressed in one block, by the first of the methods that the end of the archive names.
PACKED_ENTRY = SMALL_ENTRY | 1 << 23 | 1 << 6
# The number of that method in the header before a compressed file, and the length of this header.
PACKED_METHOD = 1
PACKED_HEADER_LENGTH = 73
# The names of the methods, of which an archive has one, with zeros up to their full length.
METHOD_NAMES = b"Oodle".ljust(160, b"\0")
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


# The type of a property. The part "of" is the type of the items of an Array, or the name of a Struct or an Enum.
class Type(NamedTuple):
    word: str
    of: object = None


# The bytes of whole numbers of 32 bits.
def numbers(*values):
    return struct.pack(f"<{len(values)}i", *values)


# The bytes of a text: its length with the zero that ends it, and its characters.
def text(value):
    content = value.encode("ascii") + b"\0"
    return numbers(len(content)) + content


# The list of names of a file, whose other parts name each by its place in the list.
class Names:
    # Starts without a name.
    def __init__(self):
        self.texts = []

    # The place of the name, which joins the list when it is new.
    def place(self, name):
        if name not in self.texts:
            self.texts.append(name)
        return self.texts.index(name)


# The header before the values of an object, which tells for each value whether it is zero and therefore left out.
def values_header(zeros):
    count = len(zeros)

    if not any(zeros):
        return struct.pack("<H", count << COUNT_SHIFT | LAST_PART)

    mask = sum(1 << place for place, zero in enumerate(zeros) if zero)
    size = 1 if count <= 8 else 2 if count <= 16 else (count + 31) // 32 * 4
    return struct.pack("<H", count << COUNT_SHIFT | LAST_PART | HAS_ZEROS) + mask.to_bytes(size, "little")


# A package with one object. The structs give the type of each property by the name of its struct or class.
class Package:
    # Starts with the import of the script package that holds every class and struct.
    def __init__(self, structs):
        self.structs = structs
        self.names = Names()
        self.imports = []
        self.imported("Package", "/Script/MadeUp", 0)

    # The bytes of a name.
    def name(self, value):
        return numbers(self.names.place(value), 0)

    # Imports the object of the class and returns its number, which is negative. The outer is the number of the import
    # that holds it.
    def imported(self, class_name, name, outer=-1):
        self.imports.append(self.name("/Script/CoreUObject") + self.name(class_name) + numbers(outer) + self.name(name)
            + numbers(0))
        return -len(self.imports)

    # The bytes of the values of a struct or class, which a dict gives by their names. A value that it lacks is zero.
    def values(self, struct_name, given):
        properties = self.structs[struct_name]
        present = [(kind, given[name]) for name, kind in properties.items() if name in given]
        return values_header([name not in given for name in properties]) + b"".join(
            self.value(kind, value) for kind, value in present)

    # The bytes of a value of the type.
    def value(self, kind, value):
        match kind.word:
            case "Bool" | "Enum":
                return struct.pack("<B", value)
            case "Int" | "Object":
                return numbers(value)
            case "Float":
                return struct.pack("<f", value)
            case "Name":
                return self.name(value)
            case "Text":
                return bytes(5) + text("") + text(value) + text(value)
            case "SoftObject":
                return b"".join(self.name(part) for part in value.split(".")) + numbers(0)
            case "Struct":
                return self.values(kind.of, value)
            case "Array":
                return numbers(len(value)) + b"".join(self.value(kind.of, item) for item in value)

        raise ValueError(f"unreal_files.py writes no value of the type {kind.word}.")

    # The bytes of the package with the object of the class, whose content is the bytes.
    def content(self, class_name, object_name, content):
        class_number = self.imported("Class", class_name)
        object_name = self.name(object_name)
        names = b"".join(text(name) + bytes(4) for name in self.names.texts)
        imports = b"".join(self.imports)
        name_start = len(self.summary(0, 0, 0, 0))
        import_start = name_start + len(names)
        export_start = import_start + len(imports)
        export_end = export_start + len(self.export(class_number, object_name, 0, 0))
        return (self.summary(name_start, import_start, export_start, export_end) + names + imports
            + self.export(class_number, object_name, len(content), export_end) + content)

    # The first part of the package, which tells where the names, the imports and the object start and where the header
    # ends. The version numbers are zero, for which CUE4Parse takes those of the engine that the app names.
    def summary(self, name_start, import_start, export_start, header_end):
        name_count = len(self.names.texts)
        return (struct.pack("<I", PACKAGE_MARK) + numbers(PACKAGE_VERSION, 0, 0, 0, 0, 0, header_end, 0)
            + struct.pack("<I", PACKAGE_FLAGS)
            + numbers(name_count, name_start, 0, 0, 0, 0, 1, export_start, len(self.imports), import_start)
            + bytes(112) + numbers(name_count) + bytes(8))

    # The entry of the object in the package, with the length and the start of its content.
    @staticmethod
    def export(class_number, object_name, length, start):
        return (numbers(class_number, 0, 0, 0) + object_name + numbers(0) + struct.pack("<2q", length, start)
            + bytes(52))


# The bytes of a package with a data table, whose rows a dict gives by their names.
def table(structs, name, row_struct, rows):
    package = Package(structs)
    content = package.values("DataTable", {"RowStruct": package.imported("ScriptStruct", row_struct)})
    content += numbers(0, len(rows))
    content += b"".join(package.name(row) + package.values(row_struct, given) for row, given in rows.items())
    return package.content("DataTable", name, content)


# The bytes of a package with the default object of a blueprint's class, which has the values.
def blueprint(structs, class_name, given):
    package = Package(structs)
    return package.content(class_name, f"Default__{class_name}", package.values(class_name, given) + numbers(0))


# The bytes in a package for one square picture of a texture. The content of a picture with SEPARATE_DATA is left out.
def picture(place, content, side):
    inline = content if place == INLINE_DATA else b""
    return struct.pack("<IiIq", place, len(content), len(content), 0) + inline + numbers(side, side, 1)


# The bytes of a package with a texture, whose pixels all have the color of 16 bits, and the bytes of the file with the
# ending .ubulk beside it. That file holds the larger picture of the texture, and the package holds the smaller one, to
# which CUE4Parse turns without an error when it cannot read the larger one.
def texture(name, color):
    package = Package({})
    tile = b"\xff\xff" + bytes(6) + struct.pack("<2H", color, color) + bytes(4)
    larger = 4 * tile
    side = 2 * TILE_SIDE
    pixels = bytes(16) + numbers(side, side, 1) + text(PIXEL_FORMAT) + numbers(0, 2)
    pixels += picture(SEPARATE_DATA, larger, side) + picture(INLINE_DATA, tile, TILE_SIDE) + numbers(0)
    content = values_header([]) + numbers(0) + b"\1\0\1\0" + numbers(1) + package.name(PIXEL_FORMAT)
    content += struct.pack("<q", len(pixels) + 8) + pixels + package.name("None")
    return package.content("Texture2D", name, content), larger


# A file that an archive holds compressed: its length before the compression, and the one block that Oodle made of it.
class Packed(NamedTuple):
    length: int
    block: bytes


# The entry of a file in the index of an archive, and the bytes of the file with the header before it, which start at
# the offset. The file is its bytes or a Packed.
def stored(file, offset):
    if isinstance(file, Packed):
        size = len(file.block)
        entry = struct.pack("<4I", PACKED_ENTRY, offset, file.length, size)
        header = struct.pack("<3qi", 0, size, file.length, PACKED_METHOD) + bytes(20) + numbers(1)
        header += struct.pack("<2qBI", PACKED_HEADER_LENGTH, PACKED_HEADER_LENGTH + size, 0, file.length)
        return entry, header + file.block

    entry = struct.pack("<3I", SMALL_ENTRY, offset, len(file))
    return entry, struct.pack("<3q", 0, len(file), len(file)) + bytes(29) + file


# The bytes of an archive with the files, which a dict gives by their paths, each as its bytes or a Packed.
def archive(files):
    content = b""
    entries = b""
    folders = {}

    for path, file in files.items():
        folder, name = path.rsplit("/", 1)
        folders.setdefault(f"{folder}/", []).append(text(name) + numbers(len(entries)))
        entry, stored_file = stored(file, len(content))
        entries += entry
        content += stored_file

    listing = numbers(len(folders)) + b"".join(
        text(folder) + numbers(len(names)) + b"".join(names) for folder, names in folders.items())
    index = (text("../../../") + numbers(len(files)) + bytes(8) + numbers(1) + bytes(36) + numbers(1)
        + struct.pack("<2q", len(content), len(listing)) + bytes(20) + numbers(len(entries)) + entries + numbers(0))
    footer = (bytes(17) + struct.pack("<Ii2q", ARCHIVE_MARK, ARCHIVE_VERSION, len(content) + len(listing), len(index))
        + bytes(20) + METHOD_NAMES)
    return content + listing + index + footer


# The bytes of a type in a mapping file.
def type_bytes(names, kind):
    number = bytes([TYPE_NUMBERS[kind.word]])

    match kind.word:
        case "Array":
            return number + type_bytes(names, kind.of)
        case "Struct":
            return number + numbers(names.place(kind.of))
        case "Enum":
            return number + type_bytes(names, Type("Byte")) + numbers(names.place(kind.of))

    return number


# The bytes of a mapping file with the structs, each a dict of types by the names of the properties, and the enums,
# each a list of names.
def mappings(structs, enums):
    names = Names()
    content = numbers(len(enums))

    for name, choices in enums.items():
        content += numbers(names.place(name)) + struct.pack("<H", len(choices))
        content += numbers(*(names.place(choice) for choice in choices))

    content += numbers(len(structs))

    for name, properties in structs.items():
        content += numbers(names.place(name), -1) + struct.pack("<2H", len(properties), len(properties))
        content += b"".join(struct.pack("<HBi", place, 1, names.place(name)) + type_bytes(names, kind)
            for place, (name, kind) in enumerate(properties.items()))

    listed = b"".join(struct.pack("<H", len(name)) + name.encode("ascii") for name in names.texts)
    content = numbers(len(names.texts)) + listed + content
    return struct.pack("<HBiB2I", MAPPINGS_MARK, MAPPINGS_VERSION, 0, 0, len(content), len(content)) + content
