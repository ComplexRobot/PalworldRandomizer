# Writes an archive (.pak) of Unreal Engine 5.1 for made_up_game_files.py, as CUE4Parse reads it. An archive holds the
# packages of unreal_files.py and other files under their paths. It can hold a file compressed, but no code here
# compresses one. The hashes are zeros, because CUE4Parse checks none.
import struct
from typing import NamedTuple

from unreal_files import numbers, text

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
# The zeros in the place of a hash.
NO_HASH = bytes(20)
# The place, the length and the hash of the index by the hashes of the paths, which these archives lack.
NO_PATH_HASH_INDEX = struct.pack("<2q", 0, 0) + NO_HASH
# The ID of the key and the mark of an encrypted index at the end of an archive whose index is not encrypted.
NO_ENCRYPTION = bytes(17)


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
        header = struct.pack("<3qi", 0, size, file.length, PACKED_METHOD) + NO_HASH + numbers(1)
        header += struct.pack("<2qBI", PACKED_HEADER_LENGTH, PACKED_HEADER_LENGTH + size, 0, file.length)
        return entry, header + file.block

    entry = struct.pack("<3I", SMALL_ENTRY, offset, len(file))
    # The file has no method of compression, no flags and no size of a block.
    header = struct.pack("<3qi", 0, len(file), len(file), 0) + NO_HASH + struct.pack("<BI", 0, 0)
    return entry, header + file


# The bytes of an archive with the files, which a dict gives by their paths, each as its bytes or a Packed.
def archive(files):
    content = bytearray()
    entries = bytearray()
    folders = {}

    for path, file in files.items():
        folder, name = path.rsplit("/", 1)
        folders.setdefault(f"{folder}/", []).append(text(name) + numbers(len(entries)))
        entry, stored_file = stored(file, len(content))
        entries += entry
        content += stored_file

    listing = numbers(len(folders)) + b"".join(
        text(folder) + numbers(len(names)) + b"".join(names) for folder, names in folders.items())
    index = (text("../../../") + numbers(len(files)) + bytes(8) + numbers(1) + NO_PATH_HASH_INDEX + numbers(1)
        + struct.pack("<2q", len(content), len(listing)) + NO_HASH + numbers(len(entries)) + entries + numbers(0))
    footer = (NO_ENCRYPTION
        + struct.pack("<Ii2q", ARCHIVE_MARK, ARCHIVE_VERSION, len(content) + len(listing), len(index))
        + NO_HASH + METHOD_NAMES)
    return bytes(content + listing + index + footer)
