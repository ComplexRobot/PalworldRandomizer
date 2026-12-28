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

from property_kind import PropertyKind
from text_files import read
from unreal_archive import Packed, archive
from unreal_files import Type, blueprint, mappings, table, texture

CORE = Path(__file__).resolve().parents[2] / "PalworldRandomizer.Core"

# The names of the files that other Python files use too. FILES tells what each of them holds.
ARCHIVE_FILE = "archive.pak"
LATER_ARCHIVE_FILE = "archive_later_version.pak"
UPDATED_ARCHIVE_FILE = "archive_updated.pak"
CUT_ARCHIVE_FILE = "archive_cut_short.pak"
ARCHIVE_WITHOUT_CAGES_FILE = "archive_without_cages.pak"
MAPPINGS_FILE = "mappings.usmap"
OLD_MAPPINGS_FILE = "mappings_old.usmap"
DAMAGED_MAPPINGS_FILE = "mappings_damaged.usmap"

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
SPAWN = "MadeUpSpawn"
SPAWN_GROUP = "MadeUpGroup"
EGG = "MadeUpEgg"
EGG_CHANCE = "MadeUpEggChance"
NEW_COLUMN = "MadeUpNewColumn"
SPAWNER_FOLDER = "/Pal/Blueprint/Spawner/"
EGG_SPAWNER = "bp_palmapobjectspawner_palegg_madeup"
PAL_ICON = "/Game/Pal/Texture/PalIcon/Normal/T_MadeUpPal.T_MadeUpPal"
WEAPON_ICON = "Pal/Content/Others/InventoryItemIcon/Texture/T_itemicon_Weapon_Bat.uasset"
RED = 0xF800

# The names in the archive for the tests of the areas. The tower human has the ending of the humans of the tower bosses.
BOSS_PAL = f"BOSS_{PAL}"
NIGHT_PAL = "MadeUpNightPal"
PLAIN_PAL = "MadeUpPlainPal"
WHALE = "KingWhale"
BOSS_HUMAN = f"BOSS_{HUMAN}"
TOWER_HUMAN = "MadeUpTowerBoss"
LONE_BOSS_SPAWNER = "BP_MonoNPCSpawnerBossBase_MadeUp"
BOSS_SQUAD_SPAWNER = "BP_SquadNPCSpawnerBossBase_MadeUp"
SQUAD_POINT = "MadeUpSquadPoint"
SQUAD_POINTS = ("BP_NPCSpawnPointComponent", "BP_NPCSpawnPointComponent1", "BP_NPCSpawnPointComponent2")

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

NUMBER = Type(PropertyKind.INT)
DECIMAL = Type(PropertyKind.FLOAT)
NAME = Type(PropertyKind.NAME)
KEY = Type(PropertyKind.STRUCT, "MadeUpKey")


# The text constants of the C# file of that name in the folder PalworldDefinitions, by their names.
def constants(name):
    source = read(CORE / "PalworldDefinitions" / f"{name}.cs")
    return dict(re.findall(r'const string (\w+) =\s*"([^"]*)";', source))


ARCHIVE = constants("GameArchive")
ASSETS = constants("AssetPaths")
SPAWNER = ASSETS["FirstFieldSpawner"].removesuffix(".uasset")


# The type of each column that CharacterData.cs reads from the character tables, by the name of the column.
def character_columns():
    names = constants("CharacterColumns")
    source = read(CORE / "Serializer" / "CharacterData.cs")
    found = re.findall(r"\((\w+)Property\)FindProp\(properties, CharacterColumns\.(\w+)\)", source)
    kinds = [(names[column], PropertyKind[word.upper()]) for word, column in found]
    return {column: Type(kind, CHOICES if kind == PropertyKind.ENUM else None) for column, kind in kinds}


# The type of each property by the names of its struct or class and its own name.
def structs(columns):
    return {
        "DataTable": {"RowStruct": Type(PropertyKind.OBJECT)},
        CHARACTER_ROW: columns,
        TEXT_ROW: {"TextData": Type(PropertyKind.TEXT)},
        PATH_ROW: {"Path": Type(PropertyKind.SOFTOBJECT)},
        CAGE_ROW: {"FieldName": NAME, "PalId": NAME, "Weight": DECIMAL, "MinLevel": NUMBER, "MaxLevel": NUMBER},
        KEY.of: {"Key": NAME},
        SPAWN: {"PalId": KEY, "NPCID": KEY, "Level": NUMBER, "Level_Max": NUMBER, "Num": NUMBER, "Num_Max": NUMBER},
        SPAWN_GROUP: {"Weight": NUMBER, "OnlyTime": Type(PropertyKind.ENUM, CHOICES),
            "PalList": Type(PropertyKind.ARRAY, Type(PropertyKind.STRUCT, SPAWN))},
        f"{SPAWNER}_C": {"SpawnGroupList": Type(PropertyKind.ARRAY, Type(PropertyKind.STRUCT, SPAWN_GROUP))},
        EGG: {"PalMonsterId": KEY},
        EGG_CHANCE: {"PalEggData": Type(PropertyKind.STRUCT, EGG), "Weight": DECIMAL},
        f"{EGG_SPAWNER}_C": {
            "SpawnPalEggLotteryDataArray": Type(PropertyKind.ARRAY, Type(PropertyKind.STRUCT, EGG_CHANCE)),
            "RespawnTimeMinutesObtained": DECIMAL,
        },
        f"{LONE_BOSS_SPAWNER}_C": {"HumanName": KEY, "OtomoName": KEY, "Level": NUMBER},
        SQUAD_POINT: {"NPCName": KEY, "OverrideLevel": NUMBER},
        f"{BOSS_SQUAD_SPAWNER}_C": dict.fromkeys(SQUAD_POINTS, Type(PropertyKind.STRUCT, SQUAD_POINT)),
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


# The path in an archive of the package that holds the object, whose own path begins at the folder of the game.
def package_path(object_path):
    return f"Pal/Content{object_path.removeprefix('/Game').rsplit('.', 1)[0]}.uasset"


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
    icons = [ASSETS["UnknownIcon"], ASSETS["CommonHumanIcon"], WEAPON_ICON, package_path(PAL_ICON)]
    textures = {path: texture(object_name(path), RED) for path in icons}
    return {
        **{ASSETS[name]: table(types, object_name(ASSETS[name]), *rows) for name, rows in tables.items()},
        ASSETS["CapturedCageTable"]: cage_table(),
        package_path(spawner):
            blueprint(types, f"{SPAWNER}_C", {"SpawnGroupList": [{"Weight": 10, "PalList": spawns}]}),
        f"Pal/Content/Pal/Blueprint/MapObject/Spawner/{EGG_SPAWNER}.uasset": blueprint(types, f"{EGG_SPAWNER}_C",
            {"SpawnPalEggLotteryDataArray": eggs, "RespawnTimeMinutesObtained": 60}),
        **{path: package for path, (package, larger) in textures.items()},
        **{path.replace(".uasset", ".ubulk"): larger for path, (package, larger) in textures.items()},
    }


# Every file of an archive by its path.
def made_up_files(version, columns, later_pals):
    return {**tested_files(version, columns, later_pals), **loaded_files()}


# An archive. The first Pal has a zero in each new column, and only the later Pals have other values there.
def made_up_archive(version=GAME_VERSION, new_columns=None, later_pals=None):
    columns = {**character_columns(), **(new_columns or {})}
    return archive(made_up_files(version, columns, later_pals or {}))


# A spawn of the character, whose field is PalId for a Pal and NPCID for a human.
def spawn(character, field="PalId", levels=(5, 7), most=1):
    return {"PalId": {}, "NPCID": {}, field: {"Key": character}, "Level": levels[0], "Level_Max": levels[1], "Num": 1,
        "Num_Max": most}


# The spawn groups of a pal spawner, one for each weight and list of spawns.
def groups(*weighted):
    return {"SpawnGroupList": [{"Weight": weight, "PalList": spawns} for weight, spawns in weighted]}


# The spawners of the archive for the tests of the areas: the class and the values of each by its folder and name. The
# spawner of the boss comes first by its folder and last by its name. The names of two others hold the words for a boss
# and a dungeon, and one starts with small letters. The last two are the spawners of human bosses.
def spawners():
    first, lone_night_pal = f"{SPAWNER}_C", (5, [spawn(NIGHT_PAL)])
    nothing = {"PalId": {}, "NPCID": {}, "Level": 1, "Level_Max": 1, "Num": 1, "Num_Max": 1}
    both = groups((10, [spawn(PAL)]), lone_night_pal)
    squad = zip(SQUAD_POINTS, (BOSS_HUMAN, HUMAN, HUMAN), strict=True)
    return {
        "ABosses/BP_PalSpawner_Sheets_z_F": (first, groups((10, [spawn(BOSS_PAL, levels=(9, 11)), spawn(PAL)]))),
        f"Spawner/{SPAWNER}": (first,
            groups((10, [spawn(PAL, most=2), spawn(HUMAN, "NPCID")]), lone_night_pal, (3, [nothing]))),
        "Spawner/BP_PalSpawner_Sheets_plain": (first,
            groups((10, [spawn(PLAIN_PAL)]), (10, [spawn(TOWER_HUMAN, "NPCID")]))),
        "Spawner/BP_PalSpawner_Sheets_MadeUpBoss": (first, both),
        "Spawner/BP_PalSpawner_Sheets_dungeon": (first, both),
        "Spawner/bp_palspawner_sheets_small": (first, both),
        f"Spawner/{LONE_BOSS_SPAWNER}": (f"{LONE_BOSS_SPAWNER}_C",
            {"HumanName": {"Key": BOSS_HUMAN}, "OtomoName": {}, "Level": 20}),
        f"Spawner/{BOSS_SQUAD_SPAWNER}": (f"{BOSS_SQUAD_SPAWNER}_C",
            {point: {"NPCName": {"Key": name}, "OverrideLevel": 20} for point, name in squad}),
    }


# The archive for the tests of the areas: more characters than the others have, the spawners of spawners(), and a cage
# and an egg spawner with two Pals each. Only PLAIN_PAL has the rarity 2.
def areas_archive():
    columns = character_columns()
    types = structs(columns)
    pal, night, boss = {"IsPal": 1, "Rarity": 1}, {"Nocturnal": 1}, {"IsBoss": 1}
    normal = {name: {**pal, "ZukanIndex": number} for number, name in enumerate((PAL, NIGHT_PAL, PLAIN_PAL, WHALE), 1)}
    normal[NIGHT_PAL] |= night
    normal[PLAIN_PAL]["Rarity"] = 2
    bosses = {f"BOSS_{name}": normal[name] | boss | {"ZukanIndex": 0} for name in (PAL, NIGHT_PAL, WHALE)}
    characters = {"MonsterTable": normal | bosses, "HumanTable": {HUMAN: {}, BOSS_HUMAN: boss, TOWER_HUMAN: {}}}
    cage = {"FieldName": "MadeUpField", "Weight": 1, "MinLevel": 3, "MaxLevel": 4}
    cages = {name: {**cage, "PalId": name} for name in (PAL, NIGHT_PAL)}
    eggs = [{"PalEggData": {"PalMonsterId": {"Key": name}}, "Weight": 1} for name in (PAL, NIGHT_PAL)]
    placed = {path: {"Path": f"/Game/Pal/Blueprint/{path}.{Path(path).name}_C"} for path in spawners()}
    return archive({
        **made_up_files(GAME_VERSION, columns, {}),
        **{ARCHIVE[name]: table(types, object_name(ARCHIVE[name]), CHARACTER_ROW, rows)
            for name, rows in characters.items()},
        ASSETS["CapturedCageTable"]: table(types, object_name(ASSETS["CapturedCageTable"]), CAGE_ROW, cages),
        ASSETS["SpawnerPlacementTable"]: table(types, object_name(ASSETS["SpawnerPlacementTable"]), PATH_ROW, placed),
        **{f"Pal/Content/Pal/Blueprint/{path}.uasset": blueprint(types, *spawner)
            for path, spawner in spawners().items()},
        f"Pal/Content/Pal/Blueprint/MapObject/Spawner/{EGG_SPAWNER}.uasset": blueprint(types, f"{EGG_SPAWNER}_C",
            {"SpawnPalEggLotteryDataArray": eggs, "RespawnTimeMinutesObtained": 60}),
    })


# An archive in which the file at the path has the content, or without that file when the content is none.
def changed_archive(path, content=None):
    files = {**made_up_files(GAME_VERSION, character_columns(), {}), path: content}
    return archive({path: content for path, content in files.items() if content is not None})


# An archive that passes the test and has as many more Pals as the count says, each with an icon of its own, so that the
# loading lasts until the app has saved them all. FILES leaves it out, because most checks write every file of that
# table, and this one is large.
def archive_with_icons(version, count):
    folder = PAL_ICON.rpartition("/")[0]
    icons = {name: f"{folder}/{name}.{name}" for name in (f"{PAL}{number}" for number in range(count))}
    files = {**tested_files(version, character_columns(), {name: {"IsPal": 1} for name in icons}), **loaded_files()}
    files[ASSETS["CharacterIconTable"]] = table(structs({}), object_name(ASSETS["CharacterIconTable"]), PATH_ROW,
        {name: {"Path": path} for name, path in {PAL: PAL_ICON, **icons}.items()})

    for name, icon in icons.items():
        path = package_path(icon)
        files[path], files[path.replace(".uasset", ".ubulk")] = texture(name, RED)

    return archive(files)


# A mapping file that lacks the last columns of the character tables, as many as the number says.
def made_up_mappings(missing=0):
    columns = list(character_columns().items())
    return mappings(structs(dict(columns[:len(columns) - missing])), {CHOICES: ["First", "Second"]})


# The function that gives the bytes of each file, by the name of the file.
FILES = {
    # Passes the test and the loading. Its settings file is compressed.
    ARCHIVE_FILE: made_up_archive,
    # That settings file before the compression.
    "settings.ini": lambda: settings(GAME_VERSION),
    # The same with another game version and a settings file that is not compressed.
    LATER_ARCHIVE_FILE: lambda: made_up_archive(LATER_VERSION),
    # As after an update of the game: another version, and a new column that only the row of the second Pal uses.
    UPDATED_ARCHIVE_FILE: lambda: made_up_archive(LATER_VERSION, {NEW_COLUMN: NUMBER},
        {"MadeUpLaterPal": {"IsPal": 1, NEW_COLUMN: 1}}),
    # Passes the test and the loading, and has areas of every kind.
    "archive_areas.pak": areas_archive,
    # Lacks its last byte.
    CUT_ARCHIVE_FILE: lambda: made_up_archive()[:-1],
    # The settings file is missing, has no version or holds a line that is no setting.
    "archive_without_settings.pak": lambda: changed_archive(ARCHIVE["ConfigPath"]),
    "archive_without_version.pak": lambda: changed_archive(ARCHIVE["ConfigPath"],
        settings("").replace(ARCHIVE["ProjectVersionKey"].encode("ascii"), b"Other")),
    "archive_damaged_settings.pak": lambda: changed_archive(ARCHIVE["ConfigPath"], settings("") + b"no setting\n"),
    # Passes the test, but the loading fails, because the table of the cages is missing.
    ARCHIVE_WITHOUT_CAGES_FILE: lambda: changed_archive(ASSETS["CapturedCageTable"]),
    # As after an update of the game that changes only the table of the cages: passes the test, but the loading fails,
    # because the row of a cage uses a column that the mapping file lacks.
    "archive_updated_cages.pak": lambda: changed_archive(ASSETS["CapturedCageTable"], cage_table(has_new_column=True)),
    # Passes the test and the loading.
    MAPPINGS_FILE: made_up_mappings,
    # As from before an update of the game: the last column is missing.
    OLD_MAPPINGS_FILE: lambda: made_up_mappings(missing=1),
    # Has only its first half.
    "mappings_cut_short.usmap": lambda: made_up_mappings()[:len(made_up_mappings()) // 2],
    # Its first byte is wrong.
    DAMAGED_MAPPINGS_FILE: lambda: b"?" + made_up_mappings()[1:],
}


# Writes every file into the folder, which it creates.
def write_files(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)

    for name, content in FILES.items():
        (folder / name).write_bytes(content())


if __name__ == "__main__":
    write_files(sys.argv[1])
