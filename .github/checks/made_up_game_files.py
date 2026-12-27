# Usage: python -B .github/checks/made_up_game_files.py <folder>
# Writes made-up game files into the folder, which it creates: one for each name in FILES. They hold no content of the
# game. The archive and the mapping file with the plain names pass the test of the app and its loading, and each other
# file has the fault or the difference that its comment in FILES names. Another Python file calls write_files, or calls
# the function that FILES holds for a name to get the bytes of that file.
#
# The paths in the archive and the columns of the character tables come from the C# files of the Core project, so a new
# column of CharacterData.cs needs no change here.
import re
import sys
from pathlib import Path

from unreal_files import Type, archive, blueprint, mappings, table, texture

CORE = Path(__file__).resolve().parents[2] / "PalworldRandomizer.Core"

# The game version in an archive, and that in one of a later version.
GAME_VERSION = "1.2.3.4"
LATER_VERSION = "1.2.4.5"

PAL = "MadeUpPal"
HUMAN = "MadeUpHuman"
CHOICES = "MadeUpChoice"
CHARACTER_ROW = "MadeUpCharacter"
TEXT_ROW = "MadeUpText"
PATH_ROW = "MadeUpPath"
CAGE_ROW = "MadeUpCage"
NEW_COLUMN = "MadeUpNewColumn"
SPAWNER_FOLDER = "/Pal/Blueprint/Spawner/"
EGG_SPAWNER = "bp_palmapobjectspawner_palegg_madeup"
PAL_ICON = "/Game/Pal/Texture/PalIcon/Normal/T_MadeUpPal.T_MadeUpPal"
WEAPON_ICON = "Pal/Content/Others/InventoryItemIcon/Texture/T_itemicon_Weapon_Bat.uasset"
RED = 0xF800

NUMBER = Type("Int")
DECIMAL = Type("Float")
NAME = Type("Name")
KEY = Type("Struct", "MadeUpKey")


# The text constants of the C# file of that name in the folder PalworldDefinitions, by their names.
def constants(name):
    source = (CORE / "PalworldDefinitions" / f"{name}.cs").read_text(encoding="utf-8")
    return dict(re.findall(r'const string (\w+) =\s*"([^"]*)";', source))


ARCHIVE = constants("GameArchive")
ASSETS = constants("AssetPaths")
SPAWNER = ASSETS["FirstFieldSpawner"].removesuffix(".uasset")


# The type of each column that CharacterData.cs reads from the character tables, by the name of the column.
def character_columns():
    names = constants("CharacterColumns")
    source = (CORE / "Serializer" / "CharacterData.cs").read_text(encoding="utf-8")
    found = re.findall(r"\((\w+)Property\)FindProp\(properties, CharacterColumns\.(\w+)\)", source)
    return {names[column]: Type(word, CHOICES if word == "Enum" else None) for word, column in found}


# The type of each property by the names of its struct or class and its own name.
def structs(columns):
    return {
        "DataTable": {"RowStruct": Type("Object")},
        CHARACTER_ROW: columns,
        TEXT_ROW: {"TextData": Type("Text")},
        PATH_ROW: {"Path": Type("SoftObject")},
        CAGE_ROW: {"FieldName": NAME, "PalId": NAME, "Weight": DECIMAL, "MinLevel": NUMBER, "MaxLevel": NUMBER},
        KEY.of: {"Key": NAME},
        "MadeUpSpawn": {"PalId": KEY, "NPCID": KEY, "Level": NUMBER, "Level_Max": NUMBER, "Num": NUMBER,
            "Num_Max": NUMBER},
        "MadeUpGroup": {"Weight": NUMBER, "OnlyTime": Type("Enum", CHOICES),
            "PalList": Type("Array", Type("Struct", "MadeUpSpawn"))},
        f"{SPAWNER}_C": {"SpawnGroupList": Type("Array", Type("Struct", "MadeUpGroup"))},
        "MadeUpEgg": {"PalMonsterId": KEY},
        "MadeUpEggChance": {"PalEggData": Type("Struct", "MadeUpEgg"), "Weight": DECIMAL},
        f"{EGG_SPAWNER}_C": {"SpawnPalEggLotteryDataArray": Type("Array", Type("Struct", "MadeUpEggChance")),
            "RespawnTimeMinutesObtained": DECIMAL},
    }


# The settings file with the game version.
def settings(version):
    return f"[{ARCHIVE['ProjectSettingsSection']}]\n{ARCHIVE['ProjectVersionKey']}={version}\n".encode("ascii")


# The name of the object in the package at the path.
def object_name(path):
    return Path(path).stem


# The character tables and the settings file, which are what the test of the app reads.
def tested_files(version, columns, later_pals):
    types = structs(columns)
    pals = {PAL: {"IsPal": 1, "ZukanIndex": 1, "Hp": 70}, **later_pals}
    humans = {HUMAN: {"OverrideNameTextID": HUMAN, "Hp": 80}}
    tables = {ARCHIVE["MonsterTable"]: pals, ARCHIVE["HumanTable"]: humans}
    return {ARCHIVE["ConfigPath"]: settings(version),
        **{path: table(types, object_name(path), CHARACTER_ROW, rows) for path, rows in tables.items()}}


# The table of the cages. With the new column, a second cage uses that column.
def cage_table(has_new_column=False):
    types = structs({})
    cages = {"First": {"FieldName": "MadeUpField", "PalId": PAL, "Weight": 1, "MinLevel": 3, "MaxLevel": 4}}

    if has_new_column:
        types[CAGE_ROW][NEW_COLUMN] = NUMBER
        cages["Later"] = {**cages["First"], NEW_COLUMN: 1}

    return table(types, object_name(ASSETS["CapturedCageTable"]), CAGE_ROW, cages)


# The files that only the loading of the app reads: names, icons, a spawner, a cage and an egg.
def loaded_files():
    types = structs({})
    spawner = f"/Game{SPAWNER_FOLDER}{SPAWNER}.{SPAWNER}_C"
    tables = {
        "PalNameTextTable": (TEXT_ROW, {f"PAL_NAME_{PAL}": {"TextData": "Made-up Pal"}}),
        "HumanNameTextTable": (TEXT_ROW, {HUMAN: {"TextData": "Made-up Human"}}),
        "BossNpcIconTable": (PATH_ROW, {HUMAN: {"Path": PAL_ICON}}),
        "CharacterIconTable": (PATH_ROW, {PAL: {"Path": PAL_ICON}}),
        "SpawnerPlacementTable": (PATH_ROW, {"First": {"Path": spawner}}),
        "DungeonSpawnerTable": (PATH_ROW, {"First": {"Path": spawner}}),
    }
    spawns = [{"PalId": {"Key": PAL}, "Level": 5, "Level_Max": 7, "Num": 1, "Num_Max": 2},
        {"PalId": {}, "NPCID": {"Key": HUMAN}, "Level": 5, "Level_Max": 7, "Num": 1, "Num_Max": 1}]
    eggs = [{"PalEggData": {"PalMonsterId": {"Key": PAL}}, "Weight": 1}]
    icons = [ASSETS["UnknownIcon"], ASSETS["CommonHumanIcon"], WEAPON_ICON,
        f"Pal/Content{PAL_ICON.removeprefix('/Game').rsplit('.', 1)[0]}.uasset"]
    textures = {path: texture(object_name(path), RED) for path in icons}
    return {
        **{ASSETS[name]: table(types, object_name(ASSETS[name]), *rows) for name, rows in tables.items()},
        ASSETS["CapturedCageTable"]: cage_table(),
        f"Pal/Content{SPAWNER_FOLDER}{SPAWNER}.uasset":
            blueprint(types, f"{SPAWNER}_C", {"SpawnGroupList": [{"Weight": 10, "PalList": spawns}]}),
        f"Pal/Content/Pal/Blueprint/MapObject/Spawner/{EGG_SPAWNER}.uasset": blueprint(types, f"{EGG_SPAWNER}_C",
            {"SpawnPalEggLotteryDataArray": eggs, "RespawnTimeMinutesObtained": 60}),
        **{path: package for path, (package, larger) in textures.items()},
        **{path.replace(".uasset", ".ubulk"): larger for path, (package, larger) in textures.items()},
    }


# An archive. The first Pal has a zero in each new column, and only the later Pals have other values there.
def made_up_archive(version=GAME_VERSION, new_columns=None, later_pals=None):
    columns = {**character_columns(), **(new_columns or {})}
    return archive({**tested_files(version, columns, later_pals or {}), **loaded_files()})


# An archive in which the file at the path has the content, or without that file when the content is none.
def changed_archive(path, content=None):
    files = {**tested_files(GAME_VERSION, character_columns(), {}), **loaded_files(), path: content}
    return archive({path: content for path, content in files.items() if content is not None})


# A mapping file that lacks the last columns of the character tables, as many as the number says.
def made_up_mappings(missing=0):
    columns = list(character_columns().items())
    return mappings(structs(dict(columns[:len(columns) - missing])), {CHOICES: ["First", "Second"]})


# The function that gives the bytes of each file, by the name of the file.
FILES = {
    # Passes the test and the loading.
    "archive.pak": made_up_archive,
    # The same with another game version.
    "archive_later_version.pak": lambda: made_up_archive(LATER_VERSION),
    # As after an update of the game: another version, and a new column that only the row of the second Pal uses.
    "archive_updated.pak": lambda: made_up_archive(LATER_VERSION, {NEW_COLUMN: NUMBER},
        {"MadeUpLaterPal": {"IsPal": 1, NEW_COLUMN: 1}}),
    # Lacks its last byte.
    "archive_cut_short.pak": lambda: made_up_archive()[:-1],
    # The settings file is missing, has no version or holds a line that is no setting.
    "archive_without_settings.pak": lambda: changed_archive(ARCHIVE["ConfigPath"]),
    "archive_without_version.pak": lambda: changed_archive(ARCHIVE["ConfigPath"],
        settings("").replace(ARCHIVE["ProjectVersionKey"].encode("ascii"), b"Other")),
    "archive_damaged_settings.pak": lambda: changed_archive(ARCHIVE["ConfigPath"], settings("") + b"no setting\n"),
    # Passes the test, but the loading fails, because the table of the cages is missing.
    "archive_without_cages.pak": lambda: changed_archive(ASSETS["CapturedCageTable"]),
    # As after an update of the game that changes only the table of the cages: passes the test, but the loading fails,
    # because the row of a cage uses a column that the mapping file lacks.
    "archive_updated_cages.pak": lambda: changed_archive(ASSETS["CapturedCageTable"], cage_table(has_new_column=True)),
    # Passes the test and the loading.
    "mappings.usmap": made_up_mappings,
    # As from before an update of the game: the last column is missing.
    "mappings_old.usmap": lambda: made_up_mappings(missing=1),
    # Has only its first half.
    "mappings_cut_short.usmap": lambda: made_up_mappings()[:len(made_up_mappings()) // 2],
    # Its first byte is wrong.
    "mappings_damaged.usmap": lambda: b"?" + made_up_mappings()[1:],
}


# Writes every file into the folder, which it creates.
def write_files(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)

    for name, content in FILES.items():
        (folder / name).write_bytes(content())


if __name__ == "__main__":
    write_files(sys.argv[1])
