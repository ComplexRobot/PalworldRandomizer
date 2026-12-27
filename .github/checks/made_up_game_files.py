# Usage: python -B .github/checks/made_up_game_files.py <folder>
# Writes made-up game files into the folder, which it creates: one for each name in FILES. They hold no content of the
# game. The archive and the mapping file with the plain names pass the test of the app and its loading, and each other
# file has the fault or the difference that its comment in FILES names. Another Python file calls write_files, or calls
# the function that FILES holds for a name to get the bytes of that file.
#
# The paths in the archive and the columns of the character tables come from the C# files of the Core project, so a new
# column of CharacterData.cs needs no change here.
import base64
import re
import sys
from pathlib import Path

from unreal_files import Packed, Type, archive, blueprint, mappings, table, texture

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
# The number of settings without a meaning, which make the settings file long enough for a compression.
SETTING_COUNT = 200

# The settings file with GAME_VERSION in Kraken, the format of Oodle that the archive of the game uses. No code here can
# make these bytes. The compressor ooz, commit 360fc8a of github.com/rarten/ooz, made them of the file settings.ini that
# this script writes, by "ooz -z --kraken --level=5 settings.ini block.ooz". The first 8 bytes of its result are left
# out, because they are a header of ooz itself. Whatever changes settings.ini calls for new bytes.
SETTINGS_BLOCK = base64.b64decode(
    "jAYABSaIBSRbTWFkZVVwU0AdPAN9khjaEUr5AhElX1/MIs8/e/72PxACkrJADoAQpwEAjACvb78K3a0yZneW8xRQqBYf0Gfvo9VdrqdLgtnDbcXG"
    "9TUaUjetWKRvSDZKalwz2kP6Wu5mudSm7ZIgoerWNNozm95RCpyeWc1kzHGPOcO9ZjJV7hrWtd2jvd11+rTiHlN3OLq3kW5vrKSitq9zs6mtxcbs"
    "ZJNCoQp17V1Nd7fN3m2UWMc2agoYHduJDJ/fvxT4EKJ3UM8meaqAPm6e1XLKm715Nv1cPeajZ/qZfo6qptEcUCSlxiCO0yl5MK2SBkaN4r7cuttX"
    "Pjt207sV25ZmzwwuVO2hp2kCil2EAm0TnWnOsrfOB1aRw9FVjhIgFaSScos7K2lqyjMMleNxbiusVKUMt4roIlweNNtT5uXGkwx8Xk6LK6sBAONg"
    "Twbuzqqjm9O7yvOZvaJ6kYrqFUKjjq5OdxN6sL4gkKayXCaqu9q8tHUalS1d3tzuK9F3NrV2ou7sS9WwhIMo3QqgQZHTM0dnRcNTMLlMeJC7Nw1b"
    "ElpOukDSgKsEBslkzm7aCaF5Aq2YAZ3jKUMaFEVHPgbjE/YtmufjVVWfXc+z9P09Q888/++fkQBq7IIzEW93yInArl006gT3Y2M8y8tymbbqEtZI"
    "SCjySPXuQayCT2G7Bk4vIqxUnGH2YFVnufJe27g6MbO06nK78U1NdU0tBluoKVBozKRwGXZjDyuMTUHsjbQ44prb5b0CPZdRJYdiCXVAprsXPVfU"
    "QbNqJJ3uucvmgEIiZXvJC2vy9ePz/f331/9/fHt9e/oFD3xTWKj27AxTF0338Thkj2vPGy6nlLutIfdcas6eqlol+qBpV8i78YGsJbPHwbS2zM7q"
    "Cgdpd4lqY9qHHNKZMb3Xq1uMF5jD1piL2eljqyYw7kxHaBw840mcQJU9cXcGE94k6A6m1R10Sj03PY0ebl+jUYmEVJgFeq/PvWdjUtE4nfr728/f"
    "3l7e//14/evX+wu/AAEXgfj8+/4/j9fX9+vt8/lbBgLnUk91zJdIrWDB5TidD2U5Lu66+JvZq4POal0k7m70vaOAWd6GZoK5vGtkHbpzFw3O6KFO"
    "k3MGHGB5zQGWfHE7ZN1U9hII93sdjDC3kZq56jthPSmbNt7VpODVZXsWO4kl2bCK0a0ImOZ1FM2NsRKZW0NVCvPuzvd7n28lwi4gBjQAwpJMwKWW"
    "ISKVXfq7RdtDbUzC9Nhq/Zm3cDgEBDVJICAMN4ERA4AyAP9ul4u5M5/24W7tjsNay8jIWtbIyHg0jKckP0U2ZSShRHqf6+FwnK+d0/naKZ2unZO/"
    "l9vtPjP3j1/n/nBYTllrHZ9lPBprX62MjIxGvx6STl+UTiKvkr4hPUmeORyWdI50inTuDwK5vOdF6U6L050XocOrxws9Z5VJO/Sg+ZSMl/zKcjI0"
    "eNax+tYyM99a1jFrXbzN3mMy5du3AABDCAkKCwwNDwACCQoLDA0aDx4BEgIDGgUeBxIJFAsWDA0NEg8UERYiExgVGhY9BQ87PhodQBwfHhEoJxIV"
    "FERITERLCRADVABdFhJKqSOMmGO9x2pwoQGJYhZIEsShWI1GSKVQbHn/ogx4mCbDtI/5+29EKgJrmzmhQFDdL99HAGLyvUd34ADaJaaXz7MBm8au"
    "FwzjoZuRI8IIrcBVQvqBSlH9nsOBAADu5rXf////4MoQQfSmENQhE7MAgDMcC4rRWRBsAQCAENZ7z7l/d/cAgA==")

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


# The settings file with the game version, which stands at its end.
def settings(version):
    others = "".join(f"MadeUpSetting{number}={number ** 5}\n" for number in range(SETTING_COUNT))
    return (f"[MadeUpSettings]\n{others}[{ARCHIVE['ProjectSettingsSection']}]\n"
        f"{ARCHIVE['ProjectVersionKey']}={version}\n").encode("ascii")


# The settings file as an archive holds it: compressed with GAME_VERSION, and plain with any other version.
def stored_settings(version):
    content = settings(version)
    return Packed(len(content), SETTINGS_BLOCK) if version == GAME_VERSION else content


# The name of the object in the package at the path.
def object_name(path):
    return Path(path).stem


# The character tables and the settings file, which are what the test of the app reads.
def tested_files(version, columns, later_pals):
    types = structs(columns)
    pals = {PAL: {"IsPal": 1, "ZukanIndex": 1, "Hp": 70}, **later_pals}
    humans = {HUMAN: {"OverrideNameTextID": HUMAN, "Hp": 80}}
    tables = {ARCHIVE["MonsterTable"]: pals, ARCHIVE["HumanTable"]: humans}
    return {ARCHIVE["ConfigPath"]: stored_settings(version),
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
    # Passes the test and the loading. Its settings file is compressed.
    "archive.pak": made_up_archive,
    # That settings file before the compression.
    "settings.ini": lambda: settings(GAME_VERSION),
    # The same with another game version and a settings file that is not compressed.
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
