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


# The text constants of the C# file of that name in the folder PalworldDefinitions, by their names.
def constants(name):
    source = read(CORE / "PalworldDefinitions" / f"{name}.cs")
    return dict(re.findall(r'const string (\w+) =\s*"([^"]*)";', source))


# The names of the files that other Python files use too. FILES tells what each of them holds.
ARCHIVE_FILE = "archive.pak"
LATER_ARCHIVE_FILE = "archive_later_version.pak"
UPDATED_ARCHIVE_FILE = "archive_updated.pak"
CUT_ARCHIVE_FILE = "archive_cut_short.pak"
ARCHIVE_WITHOUT_CAGES_FILE = "archive_without_cages.pak"
BROKEN_ICONS_ARCHIVE_FILE = "archive_broken_icons.pak"
BROKEN_LISTS_ARCHIVE_FILE = "archive_broken_lists.pak"
MAPPINGS_FILE = "mappings.usmap"
OLD_MAPPINGS_FILE = "mappings_old.usmap"
DAMAGED_MAPPINGS_FILE = "mappings_damaged.usmap"

# The game version in an archive, and that in one of a later version.
GAME_VERSION = "1.2.3.4"
LATER_VERSION = "1.2.4.5"

# The prefixes and suffixes of the names of characters and spawners, and the prefix of the ID of the text with a name.
AFFIXES = constants("NameAffixes")
BOSS_PREFIX = AFFIXES["BossPrefix"]
TOWER_BOSS_PREFIX = AFFIXES["TowerBossPrefix"]
RAID_BOSS_PREFIX = AFFIXES["RaidBossPrefix"]
PREDATOR_PREFIX = AFFIXES["PredatorPrefix"]
SUMMON_PREFIX = AFFIXES["SummonPrefix"]
PAL_TEXT_PREFIX = AFFIXES["PalNameTextPrefix"]
QUEST_SUFFIX = AFFIXES["QuestSuffix"]
OILRIG_SUFFIX = AFFIXES["OilrigSuffix"]
OTOMO_SUFFIX = AFFIXES["OtomoSuffix"]
SECOND_VARIANT_SUFFIX = AFFIXES["SecondVariantSuffix"]
SPAWNER_SHEETS_PREFIX = AFFIXES["PalSpawnerSheetsPrefix"]

PAL = "MadeUpPal"
HUMAN = "MadeUpHuman"
CHOICES = "MadeUpChoice"
# The names of the choices of CHOICES. The second one is also a species with an icon, and the last two are weapons that
# the app knows.
CHOICE_NAMES = ("First", "Second", "MeleeWeapon", "Katana")
CHARACTER_ROW = "MadeUpCharacter"
TEXT_ROW = "MadeUpText"
PATH_ROW = "MadeUpPath"
CAGE_ROW = "MadeUpCage"
SPAWN = "MadeUpSpawn"
SPAWN_GROUP = "MadeUpGroup"
EGG = "MadeUpEgg"
EGG_CHANCE = "MadeUpEggChance"
NEW_COLUMN = "MadeUpNewColumn"
# An element type and a kind of work suitability that are new to the app, and a Pal that has both.
NEW_ELEMENT = "MadeUpNewElement"
NEW_WORK = "MadeUpNewWork"
NEW_PAL = "MadeUpNewPal"
SPAWNER_FOLDER = "/Pal/Blueprint/Spawner/"
EGG_SPAWNER = "bp_palmapobjectspawner_palegg_madeup"
# The ID of the text with the name of PAL.
PAL_TEXT = f"{PAL_TEXT_PREFIX}{PAL}"
PAL_ICON = "/Game/Pal/Texture/PalIcon/Normal/T_MadeUpPal.T_MadeUpPal"
WEAPON_ICON = "Pal/Content/Others/InventoryItemIcon/Texture/T_itemicon_Weapon_Bat.uasset"
RED = 0xF800

# The names of PAL and HUMAN by the folder of their language in the archive. The one without a folder is Japanese, as in
# the archive of the game. In German, HUMAN has a placeholder of the game in place of a name. The archive lacks every
# other language.
NAMES = {
    None: ("架空のパル", "架空の人間"),
    "en": ("Made-up Pal", "Made-up Human"),
    "de": ("Erfundenes Pal", "de_Text"),
    "es": ("Pal inventado", "Humano inventado"),
    "es-MX": ("Pal imaginario", "Humano imaginario"),
}

# The places in ELEMENT_NAMES of the element types of PAL, and the kinds of work suitability that it has with their
# levels. HUMAN has none of both.
PAL_ELEMENTS = {"ElementType1": 4, "ElementType2": 9}
PAL_WORK = {"Watering": 1, "MonsterFarm": 3}

# The rows whose word is missing in a language, by the folder of the language, with the placeholder in its place. The
# word for a tower is thus the English one in German. English and German have no heading of the level at all.
PLACEHOLDERS = {"en": {"Level": "en Text"}, "de": {"Level": "-", "TowerBoss": "de Text"}}

# The names in the archive for the tests of the areas. The tower human has the ending of the humans of the tower bosses.
BOSS_PAL = f"{BOSS_PREFIX}{PAL}"
NIGHT_PAL = "MadeUpNightPal"
NIGHT_WORK = "Watering"
PLAIN_PAL = "MadeUpPlainPal"
WHALE = "KingWhale"
BOSS_HUMAN = f"{BOSS_PREFIX}{HUMAN}"
TOWER_HUMAN = "MadeUpTowerBoss"
UNLISTED_PAL = "MadeUpUnlistedPal"
LONE_BOSS_SPAWNER = "BP_MonoNPCSpawnerBossBase_MadeUp"
BOSS_SQUAD_SPAWNER = "BP_SquadNPCSpawnerBossBase_MadeUp"
SQUAD_POINT = "MadeUpSquadPoint"
SQUAD_POINTS = ("BP_NPCSpawnPointComponent", "BP_NPCSpawnPointComponent1", "BP_NPCSpawnPointComponent2")

# Names in the archives for the tests of the groups, of the choices and of the icons.
YAKUSHIMA_PAL = "YakushimaMadeUp"
WORLD_TREE_DRAGON = "WorldTreeDragon"
LOST_PAL = "MadeUpLostPal"
HUNTER = "Hunter_Bat"
SECOND_RAID_PAL = f"{RAID_BOSS_PREFIX}{PAL}{SECOND_VARIANT_SUFFIX}"
RUSH_PAL = f"{BOSS_PREFIX}{PAL}_Rush"
NUMBERED_HUMAN = f"{HUMAN}_01"

# The characters that the archive for the tests of the groups adds to those of the archive for the tests of the areas.
# Each group that the latter leaves empty gets one. BOSS_PREFIX with TOWER_HUMAN is a human boss, although it also has
# the ending of the humans of the tower bosses. SnowBoss is one of the tower humans whose names the app holds, because
# the game has none. The Pal with OTOMO_SUFFIX is a tower boss by its name only, and the last boss has that ending in
# another case. The last five bosses, the last four Pals and the last human are additional symbols.
GROUP_BOSSES = (f"{BOSS_PREFIX}{YAKUSHIMA_PAL}", f"{TOWER_BOSS_PREFIX}{PAL}", f"{RAID_BOSS_PREFIX}{PAL}",
    f"{PREDATOR_PREFIX}{PAL}", f"{BOSS_PREFIX}{UNLISTED_PAL}", f"{TOWER_BOSS_PREFIX}{PAL}{SECOND_VARIANT_SUFFIX}",
    SECOND_RAID_PAL, f"{PREDATOR_PREFIX}{PAL}{QUEST_SUFFIX}", f"{BOSS_PREFIX}{WHALE}{OTOMO_SUFFIX.lower()}")
GROUP_PALS = (YAKUSHIMA_PAL, f"{TOWER_BOSS_PREFIX}{PAL}{OTOMO_SUFFIX}", WORLD_TREE_DRAGON,
    f"{AFFIXES['PolicePrefix']}{PAL}", UNLISTED_PAL, f"{SUMMON_PREFIX}{PAL}", f"{PAL}{OILRIG_SUFFIX}",
    f"{PAL}{QUEST_SUFFIX}")
GROUP_HUMANS = (HUNTER, "Police_Rifle", "Guard_Rifle", "SalesPerson", "PalDealer", "PalPassive_Doctor",
    "Female_Presenter01", "MobuVillager", f"{BOSS_PREFIX}{TOWER_HUMAN}", "SnowBoss", "Visitor_Recruiter")
LONE_PAL_SPAWNERS = ("allarea", "solo", "dungeon_solo", "dungeon_boss")

# What the archive for the tests of the choices adds to that for the tests of the areas. The first Pals have a number in
# the Palpedia, and all of them but the two of RARE_PALS have the rarity 1. The rare one of the first Pals is too rare
# for a cage. The original groups write IceWitch in another case, as those of the game do. The last boss and the last
# two Pals have no normal form. The second hunter attacks on sight.
RARE_PAL = "MadeUpRarePal"
DARK_PAL = f"{PAL}_Dark"
PARTNER = "MadeUpPartner"
CENTAUR, DEER, ICE_WITCH = "BlackCentaur", "WhiteDeer", "IceWitch"
CHOICE_PALS = (DARK_PAL, PARTNER, CENTAUR, DEER, ICE_WITCH, RARE_PAL)
RARE_PALS = (RARE_PAL, WORLD_TREE_DRAGON)
CHOICE_BOSSES = (*(f"{BOSS_PREFIX}{name}" for name in CHOICE_PALS[:-1]),
    f"{TOWER_BOSS_PREFIX}{LOST_PAL}{SECOND_VARIANT_SUFFIX}")
QUEST_PAL = f"{AFFIXES['QuestPrefix']}{PAL}"
OTHER_PALS = (WORLD_TREE_DRAGON, QUEST_PAL, f"{SUMMON_PREFIX}{LOST_PAL}", f"MadeUpOtherLostPal{OILRIG_SUFFIX}")
HUNTERS = (HUNTER, "Hunter_Rifle")
INVADER = f"{HUNTER}_Invader"
LATER_CAGE = "MadeUpLaterField"
LATER_EGG_SPAWNER = "bp_palmapobjectspawner_palegg_second"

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

# The values of a normal Pal and those of a boss that the archives with more characters share.
NORMAL_PAL = {"IsPal": 1, "Rarity": 1}
BOSS_VALUES = {"IsBoss": 1}

# The content of a file that no reader takes for a package.
NO_PACKAGE = b"no package"

ARCHIVE = constants("GameArchive")
ASSETS = constants("AssetPaths")
WORDS = constants("WordRows")
SPAWNER = ASSETS["FirstFieldSpawner"].removesuffix(".uasset")


# The names in the list of the C# file of that name in the folder PalworldDefinitions.
def known(name):
    return tuple(re.findall(r'"(\w+)"', read(CORE / "PalworldDefinitions" / f"{name}.cs")))


KNOWN_ELEMENTS = known("KnownElementTypes")
WORK_KINDS = known("KnownWorkKinds")
ELEMENT_ENUM = constants("ElementEnum")
ELEMENTS = ELEMENT_ENUM["Name"]

# The first choice of an enum of the game, which stands for no value, and the one that Unreal Engine adds at the end.
NO_VALUE = ELEMENT_ENUM["None"]
ENUM_END = ELEMENT_ENUM["End"]

# The choices of ELEMENTS.
ELEMENT_NAMES = (NO_VALUE, *KNOWN_ELEMENTS, NEW_ELEMENT, ENUM_END)
PICTURE_MAP = constants("PictureWidget")["PictureMap"]

# The enum of the game with the kinds of work suitability, and its choices. ANY_WORK is no kind, but has a picture too.
WORK_ENUM = "EPalWorkSuitability"
ANY_WORK = "Anyone"
WORK_NAMES = (NO_VALUE, *WORK_KINDS, ANY_WORK, NEW_WORK, ENUM_END)

# The names of the columns of the character tables, by the names of their constants.
CHARACTER_COLUMNS = constants("CharacterColumns")


# The name of the column with the level of the kind of work suitability.
def work_column(kind):
    return f"{CHARACTER_COLUMNS['WorkSuitabilityStart']}{kind}"


# The type of each column that only the lists of the page need, by the name of the column.
def list_columns():
    return {**dict.fromkeys(PAL_ELEMENTS, Type(PropertyKind.ENUM, ELEMENTS)),
        **{work_column(kind): NUMBER for kind in WORK_KINDS}}


# The type of each column that CharacterData.cs reads from the character tables, by the name of the column.
def character_columns():
    source = read(CORE / "Serializer" / "CharacterData.cs")
    found = re.findall(r"\((\w+)Property\)FindProp\(properties, CharacterColumns\.(\w+)\)", source)
    kinds = [(CHARACTER_COLUMNS[column], PropertyKind[word.upper()]) for word, column in found]
    return {**list_columns(),
        **{column: Type(kind, CHOICES if kind == PropertyKind.ENUM else None) for column, kind in kinds}}


# The name of the class of the blueprint with that name.
def class_of(name):
    return f"{name}_C"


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
        class_of(SPAWNER): {"SpawnGroupList": Type(PropertyKind.ARRAY, Type(PropertyKind.STRUCT, SPAWN_GROUP))},
        EGG: {"PalMonsterId": KEY},
        EGG_CHANCE: {"PalEggData": Type(PropertyKind.STRUCT, EGG), "Weight": DECIMAL},
        class_of(EGG_SPAWNER): {
            "SpawnPalEggLotteryDataArray": Type(PropertyKind.ARRAY, Type(PropertyKind.STRUCT, EGG_CHANCE)),
            "RespawnTimeMinutesObtained": DECIMAL,
        },
        **{class_of(object_name(ASSETS[widget])): {
            PICTURE_MAP: Type(PropertyKind.MAP, (Type(PropertyKind.ENUM, enum), Type(PropertyKind.OBJECT)))}
            for widget, enum in (("ElementWidget", ELEMENTS), ("WorkWidget", WORK_ENUM))},
        class_of(LONE_BOSS_SPAWNER): {"HumanName": KEY, "OtomoName": KEY, "Level": NUMBER},
        SQUAD_POINT: {"NPCName": KEY, "OverrideLevel": NUMBER},
        class_of(BOSS_SQUAD_SPAWNER): dict.fromkeys(SQUAD_POINTS, Type(PropertyKind.STRUCT, SQUAD_POINT)),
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


# The path in an archive with the package of the table there.
def table_at(types, path, row_struct, rows):
    return path, table(types, object_name(path), row_struct, rows)


# The path in an archive of the table in the folder of a language, or in none for Japanese. The name is that of the
# constant of AssetPaths.cs with the path of the Japanese table.
def localized_path(name, folder):
    return ASSETS[name].replace("/Content/", f"/Content/L10N/{folder}/") if folder else ASSETS[name]


SPANISH_PAL_NAMES = localized_path("PalNameTextTable", "es")


# The path in an archive of the egg spawner with its package, which holds an egg of each Pal.
def egg_spawner(types, *pals, name=EGG_SPAWNER):
    eggs = [{"PalEggData": {"PalMonsterId": {"Key": pal}}, "Weight": 1} for pal in pals]
    return (f"Pal/Content/Pal/Blueprint/MapObject/Spawner/{name}.uasset", blueprint(types,
        class_of(EGG_SPAWNER), {"SpawnPalEggLotteryDataArray": eggs, "RespawnTimeMinutesObtained": 60}))


# A row of the table of the cages.
def cage(pal, field="MadeUpField"):
    return {"FieldName": field, "PalId": pal, "Weight": 1, "MinLevel": 3, "MaxLevel": 4}


# A spawn of the character, whose field is PalId for a Pal and NPCID for a human.
def spawn(character, field="PalId", levels=(5, 7), most=1):
    return {"PalId": {}, "NPCID": {}, field: {"Key": character}, "Level": levels[0], "Level_Max": levels[1], "Num": 1,
        "Num_Max": most}


# The spawn groups of a pal spawner, one for each weight and list of spawns.
def groups(*weighted):
    return {"SpawnGroupList": [{"Weight": weight, "PalList": spawns} for weight, spawns in weighted]}


# The weight and the spawns of the first group of SPAWNER.
def first_group():
    return 10, [spawn(PAL, most=2), spawn(HUMAN, "NPCID")]


# The character tables and the settings file, which are what the test of the app reads.
def tested_files(version, columns, later_pals):
    types = structs(columns)
    work = {work_column(kind): level for kind, level in PAL_WORK.items()}
    pals = {PAL: {"IsPal": 1, "ZukanIndex": 1, "Hp": 70, **PAL_ELEMENTS, **work}, **later_pals}
    humans = {HUMAN: {"OverrideNameTextID": HUMAN, "Hp": 80}}
    return dict([
        (ARCHIVE["ConfigPath"], stored_settings(version)),
        table_at(types, ARCHIVE["MonsterTable"], CHARACTER_ROW, pals),
        table_at(types, ARCHIVE["HumanTable"], CHARACTER_ROW, humans),
    ])


# The path of the table of the cages with its package. With the new column, a second cage uses that column.
def cage_table(has_new_column=False):
    types = structs({})
    cages = {"First": cage(PAL)}

    if has_new_column:
        types[CAGE_ROW][NEW_COLUMN] = NUMBER
        cages["Later"] = {**cage(PAL), NEW_COLUMN: 1}

    return table_at(types, ASSETS["CapturedCageTable"], CAGE_ROW, cages)


# The paths of the tables of the names in every language of NAMES with their packages.
def name_tables():
    types = structs({})
    return [table_at(types, localized_path(name, folder), TEXT_ROW, {text_id: {"TextData": text}})
        for folder, (pal, human) in NAMES.items()
        for name, text_id, text in (("PalNameTextTable", PAL_TEXT, pal), ("HumanNameTextTable", HUMAN, human))]


# The path of the table of the European Spanish names of the Pals with its package, whose second row uses a column that
# the mapping file lacks.
def damaged_name_table():
    types = structs({})
    types[TEXT_ROW][NEW_COLUMN] = NUMBER
    name = {"TextData": NAMES["es"][0]}
    return table_at(types, SPANISH_PAL_NAMES, TEXT_ROW, {PAL_TEXT: name, "Later": {**name, NEW_COLUMN: 1}})


# The made-up word in the row of WORD_ROWS in the folder of a language, or its placeholder.
def word(row, folder):
    return PLACEHOLDERS.get(folder, {}).get(row) or f"Made-up {row} in {folder or 'ja'}"


# The name of the row with the word for the element type.
def element_row(name):
    return f"{WORDS['_elementStart']}{name}"


# The name of the row with the word for the kind of work suitability.
def work_row(name):
    return f"{WORDS['_workStart']}{name}"


# The rows of the table of the words, by the name of the constant of WordRows.cs with the name of the row, or by the
# name of the element type or the kind of work suitability.
WORD_ROWS = {**{name: row for name, row in WORDS.items() if name not in ("Predator", "_elementStart", "_workStart")},
    **{name: element_row(name) for name in KNOWN_ELEMENTS},
    **{name: work_row(name) for name in WORK_KINDS}}


# The paths of both tables with the words that the page shows, in the folder of a language, with their packages. The
# first one also has a row that the app does not need and the new rows, and lacks the rows that are left out.
def word_tables(folder, left_out=(), new_rows=None):
    types = structs({})
    rows = {"MadeUpOther": {"TextData": "none"}, **(new_rows or {}),
        **{row: {"TextData": word(name, folder)} for name, row in WORD_ROWS.items() if name not in left_out}}
    return [table_at(types, localized_path("WordTable", folder), TEXT_ROW, rows),
        table_at(types, localized_path("NamePrefixTextTable", folder), TEXT_ROW,
            {WORDS["Predator"]: {"TextData": word("Predator", folder)}})]


# The path of the picture of that name in the folder with those of the element types and the kinds of work suitability,
# as the game names an object.
def value_picture(picture):
    return f"/Game/Pal/Texture/UI/InGame/{picture}.{picture}"


# The path of the picture of the element type. The numbers follow the element types.
def element_picture(name):
    return value_picture(f"T_Icon_element_s_0{KNOWN_ELEMENTS.index(name)}" if name in KNOWN_ELEMENTS else f"T_{name}")


# The same for a kind of work suitability. The numbers go the other way round than the kinds, because those of the game
# do not follow the kinds either.
def work_picture(name):
    return value_picture(f"T_icon_palwork_{WORK_KINDS[::-1].index(name):02}" if name in WORK_KINDS else f"T_{name}")


# The path in an archive of the widget whose path AssetPaths.cs has under the name, with its package. It leads from the
# choices of the enum to their pictures.
def picture_widget(widget, enum, pictures):
    path = ASSETS[widget]
    named = {f"{enum}::{name}": picture for name, picture in pictures.items()}
    return path, blueprint(structs({}), class_of(object_name(path)), {PICTURE_MAP: named})


# The same of the widget that leads to the pictures of the element types.
def element_widget(names):
    return picture_widget("ElementWidget", ELEMENTS, {name: element_picture(name) for name in names})


# The same of the widget that leads to the pictures of the kinds of work suitability.
def work_widget(names):
    return picture_widget("WorkWidget", WORK_ENUM, {name: work_picture(name) for name in (*names, ANY_WORK)})


# The files of a red picture at each of the paths in an archive, which can have an empty edge.
def picture_files(*paths, has_empty_edge=False):
    return {file: content for path in paths for file, content in zip(
        (path, path.replace(".uasset", ".ubulk")), texture(object_name(path), RED, has_empty_edge), strict=True)}


# The first half of the package of a red picture at the path in an archive.
def half_picture(path):
    whole, _ = texture(object_name(path), RED)
    return whole[:len(whole) // 2]


# The files that only the loading of the app reads: names, words, icons, a spawner, a cage and an egg.
def loaded_files():
    types = structs({})
    spawner = f"/Game{SPAWNER_FOLDER}{SPAWNER}.{class_of(SPAWNER)}"
    tables = {
        "BossNpcIconTable": (PATH_ROW, {HUMAN: {"Path": PAL_ICON}}),
        "CharacterIconTable": (PATH_ROW, {PAL: {"Path": PAL_ICON}}),
        "SpawnerPlacementTable": (PATH_ROW, {"First": {"Path": spawner}}),
        "DungeonSpawnerTable": (PATH_ROW, {"First": {"Path": spawner}}),
    }
    icons = [ASSETS["UnknownIcon"], ASSETS["CommonHumanIcon"], WEAPON_ICON, package_path(PAL_ICON),
        *(package_path(element_picture(name)) for name in KNOWN_ELEMENTS)]
    cut_icons = [ASSETS["AlphaSymbol"], ASSETS["NightSymbol"],
        *(package_path(work_picture(name)) for name in WORK_KINDS)]
    return dict([
        *name_tables(),
        *(table for folder in NAMES for table in word_tables(folder)),
        *(table_at(types, ASSETS[name], *rows) for name, rows in tables.items()),
        cage_table(),
        element_widget(KNOWN_ELEMENTS),
        work_widget(WORK_KINDS),
        (package_path(spawner), blueprint(types, class_of(SPAWNER), groups(first_group()))),
        egg_spawner(types, PAL),
    ]) | picture_files(*icons) | picture_files(*cut_icons, has_empty_edge=True)


# Every file of an archive by its path.
def made_up_files(version, columns, later_pals):
    return {**tested_files(version, columns, later_pals), **loaded_files()}


# An archive. The first Pal has a zero in each new column, and only the later Pals have other values there.
def made_up_archive(version=GAME_VERSION, new_columns=None, later_pals=None):
    columns = {**character_columns(), **(new_columns or {})}
    return archive(made_up_files(version, columns, later_pals or {}))


# The spawners of the archive for the tests of the areas: the class and the values of each by its folder and name. The
# spawner of the boss comes first by its folder and last by its name. The names of two others hold the words for a boss
# and a dungeon, and one starts with small letters. The last two are the spawners of human bosses.
def spawners():
    pal_class, lone_night_pal = class_of(SPAWNER), (5, [spawn(NIGHT_PAL)])
    nothing = {"PalId": {}, "NPCID": {}, "Level": 1, "Level_Max": 1, "Num": 1, "Num_Max": 1}
    both = groups((10, [spawn(PAL)]), lone_night_pal)
    squad = zip(SQUAD_POINTS, (BOSS_HUMAN, HUMAN, HUMAN), strict=True)
    return {
        f"ABosses/{SPAWNER_SHEETS_PREFIX}z_F": (pal_class,
            groups((10, [spawn(BOSS_PAL, levels=(9, 11)), spawn(PAL)]))),
        f"Spawner/{SPAWNER}": (pal_class, groups(first_group(), lone_night_pal, (3, [nothing]))),
        f"Spawner/{SPAWNER_SHEETS_PREFIX}plain": (pal_class,
            groups((10, [spawn(PLAIN_PAL)]), (10, [spawn(TOWER_HUMAN, "NPCID")]))),
        f"Spawner/{SPAWNER_SHEETS_PREFIX}MadeUpBoss": (pal_class, both),
        f"Spawner/{SPAWNER_SHEETS_PREFIX}dungeon": (pal_class, both),
        f"Spawner/{SPAWNER_SHEETS_PREFIX.lower()}small": (pal_class, both),
        f"Spawner/{LONE_BOSS_SPAWNER}": (class_of(LONE_BOSS_SPAWNER),
            {"HumanName": {"Key": BOSS_HUMAN}, "OtomoName": {}, "Level": 20}),
        f"Spawner/{BOSS_SQUAD_SPAWNER}": (class_of(BOSS_SQUAD_SPAWNER),
            {point: {"NPCName": {"Key": name}, "OverrideLevel": 20} for point, name in squad}),
    }


# The archive for the tests of the areas: more characters than the others have, the spawners of spawners(), and a cage
# and an egg spawner with two Pals each. Only PLAIN_PAL has the rarity 2, and only NIGHT_PAL and its boss form have a
# kind of work suitability. HUMAN deals more damage than the cap that a preview of 3.0 wrote into its PalSchema files,
# so a test can see that no file caps the damage any more. The archive also gets the rows of more Pals and humans, more
# spawners, more files by their paths, which replace those there, and more English names of Pals by the IDs of their
# texts.
def areas_archive(more_pals=None, more_humans=None, more_spawners=None, more_files=None, more_names=None):
    columns = character_columns()
    types = structs(columns)
    normal = {name: {**NORMAL_PAL, "ZukanIndex": number}
        for number, name in enumerate((PAL, NIGHT_PAL, PLAIN_PAL, WHALE), 1)}
    normal[NIGHT_PAL] |= {"Nocturnal": 1, work_column(NIGHT_WORK): 1}
    normal[PLAIN_PAL]["Rarity"] = 2
    bosses = {f"{BOSS_PREFIX}{name}": normal[name] | BOSS_VALUES | {"ZukanIndex": 0}
        for name in (PAL, NIGHT_PAL, WHALE)}
    humans = {HUMAN: {"EnemyInflictDamageRate": 5}, BOSS_HUMAN: BOSS_VALUES, TOWER_HUMAN: {}}
    all_spawners = spawners() | (more_spawners or {})
    names = {PAL_TEXT: NAMES["en"][0]} | (more_names or {})
    placed = {path: {"Path": f"/Game/Pal/Blueprint/{path}.{class_of(Path(path).name)}"} for path in all_spawners}
    return archive_of(made_up_files(GAME_VERSION, columns, {}) | dict([
        table_at(types, ARCHIVE["MonsterTable"], CHARACTER_ROW, normal | bosses | (more_pals or {})),
        table_at(types, ARCHIVE["HumanTable"], CHARACTER_ROW, humans | (more_humans or {})),
        table_at(types, ASSETS["CapturedCageTable"], CAGE_ROW, {name: cage(name) for name in (PAL, NIGHT_PAL)}),
        table_at(types, ASSETS["SpawnerPlacementTable"], PATH_ROW, placed),
        *((package_path(placed[path]["Path"]), blueprint(types, *spawner)) for path, spawner in all_spawners.items()),
        egg_spawner(types, PAL, NIGHT_PAL),
        table_at(types, localized_path("PalNameTextTable", "en"), TEXT_ROW,
            {text_id: {"TextData": name} for text_id, name in names.items()}),
    ]) | (more_files or {}))


# The archive for the tests of the groups: what the one for the tests of the areas holds, the element types of PAL, the
# characters of GROUP_BOSSES, GROUP_PALS and GROUP_HUMANS, and a spawner with one Pal for each of LONE_PAL_SPAWNERS.
# Their names hold the word for spawn points all over the map, no word, the word for a dungeon, and the words for a
# dungeon and a boss.
def groups_archive():
    lone_pal = (class_of(SPAWNER), groups((10, [spawn(PAL)])))
    pals = {PAL: NORMAL_PAL | {"ZukanIndex": 1, **PAL_ELEMENTS}, **dict.fromkeys(GROUP_PALS, NORMAL_PAL)}
    return areas_archive(dict.fromkeys(GROUP_BOSSES, NORMAL_PAL | BOSS_VALUES) | pals,
        dict.fromkeys(GROUP_HUMANS, {}) | {f"{BOSS_PREFIX}{TOWER_HUMAN}": BOSS_VALUES},
        {f"Spawner/{SPAWNER_SHEETS_PREFIX}{name}": lone_pal for name in LONE_PAL_SPAWNERS})


# The archive for the tests of the night groups: what the one for the tests of the areas holds, 27 more nocturnal Pals
# and two spawners with far more groups than the others, 12 and 14. The 28 nocturnal Pals have the rarities from 1 to 7,
# four each. With its three other Pals the archive has as many Pals as its overworld areas have groups.
def night_archive():
    pals = {f"{NIGHT_PAL}{number}": {"IsPal": 1, "ZukanIndex": 4 + number, "Nocturnal": 1, "Rarity": 1 + number % 7}
        for number in range(1, 28)}
    pair = [(10, [spawn(PAL)]), (10, [spawn(NIGHT_PAL)])]
    return areas_archive(pals, more_spawners={
        f"Spawner/{SPAWNER_SHEETS_PREFIX}{name}": (class_of(SPAWNER), groups(*pair * count))
        for name, count in (("dense", 6), ("wide", 7))})


# The archive for the tests of the choices: what the one for the tests of the areas holds, the characters of the
# constants above, five more spawners, a second cage and a second egg spawner. The spawners hold the lone Pal of the
# starting area, groups with companions of a Pal and of a human, the forms for a quest and for invaders, and two bosses
# with companions.
def choices_archive():
    numbered = {name: {**NORMAL_PAL, "ZukanIndex": number} for number, name in enumerate(CHOICE_PALS, 5)}
    pals = numbered | dict.fromkeys(CHOICE_BOSSES, NORMAL_PAL | BOSS_VALUES) | dict.fromkeys(OTHER_PALS, NORMAL_PAL)
    pals |= {name: pals[name] | {"Rarity": 10} for name in RARE_PALS}
    pal_class, types = class_of(SPAWNER), structs({})
    other_case = ICE_WITCH.capitalize()
    spawn_lists = {
        "green_A_SheepBall": ([spawn(PAL)],),
        "companions": ([spawn(DEER), spawn(PAL)], [spawn(name, "NPCID") for name in HUNTERS]),
        "forms": ([spawn(QUEST_PAL)], [spawn(INVADER, "NPCID")]),
        "ice_boss": ([spawn(f"{BOSS_PREFIX}{other_case}"), spawn(other_case)],),
        "partner_boss": ([spawn(f"{BOSS_PREFIX}{PARTNER}"), spawn(f"{BOSS_PREFIX}{CENTAUR}")],),
    }
    cages = [cage(PAL), cage(NIGHT_PAL), cage(PAL, LATER_CAGE), cage(NIGHT_PAL, LATER_CAGE)]
    return areas_archive(pals, {HUNTERS[0]: {}, HUNTERS[1]: {"AIResponse": "Warlike"}, INVADER: {}},
        {f"Spawner/{SPAWNER_SHEETS_PREFIX}{name}": (pal_class, groups(*((10, spawns) for spawns in lists)))
            for name, lists in spawn_lists.items()},
        dict([
            table_at(types, ASSETS["CapturedCageTable"], CAGE_ROW, {f"{n}": row for n, row in enumerate(cages)}),
            egg_spawner(types, PAL, NIGHT_PAL, name=LATER_EGG_SPAWNER),
        ]))


# The archive for the questions of host-questions: what the one for the tests of the areas holds, a predator, a boss of
# a tower and a human with a group of its own. PLAIN_PAL has one element type. The general icon of the Pals is missing,
# so most of them have none.
def kinds_archive():
    plain = {**NORMAL_PAL, "ZukanIndex": 3, "Rarity": 2, "ElementType1": PAL_ELEMENTS["ElementType1"]}
    bosses = dict.fromkeys((f"{PREDATOR_PREFIX}{PAL}", f"{TOWER_BOSS_PREFIX}{PAL}"), NORMAL_PAL | BOSS_VALUES)
    return areas_archive({PLAIN_PAL: plain, **bosses}, {HUNTER: {}}, more_files={ASSETS["UnknownIcon"]: None})


# An archive of the files, without those whose content is none.
def archive_of(files):
    return archive({path: content for path, content in files.items() if content is not None})


# An archive in which the file at the path has the content, or without that file when the content is none.
def changed_archive(path, content=None):
    return changed_archive_with({path: content})


# The same for several files, whose contents a dict gives by their paths.
def changed_archive_with(changes):
    return archive_of({**made_up_files(GAME_VERSION, character_columns(), {}), **changes})


# The files that give each Pal of the names an icon of its own.
def own_icons(names):
    folder = PAL_ICON.rpartition("/")[0]
    icons = {name: f"{folder}/{name}.{name}" for name in names}
    paths = {name: {"Path": path} for name, path in {PAL: PAL_ICON, **icons}.items()}
    table = table_at(structs({}), ASSETS["CharacterIconTable"], PATH_ROW, paths)
    return dict([table]) | picture_files(*map(package_path, icons.values()))


# An archive that passes the test and has as many more Pals as the count says, each with an icon of its own, so that the
# loading lasts until the app has saved them all. FILES leaves it out, because most checks write every file of that
# table, and this one is large.
def archive_with_icons(version, count):
    names = [f"{PAL}{number}" for number in range(count)]
    files = {**tested_files(version, character_columns(), {name: {"IsPal": 1} for name in names}), **loaded_files()}
    return archive(files | own_icons(names))


# The pictures that only the archives for the tests of the icons hold: that of the species that the second choice names,
# that of a human, that of a human boss and that of the last weapon among the choices.
SPECIES_ICON = "/Game/Pal/Texture/PalIcon/Normal/T_MadeUpSpecies.T_MadeUpSpecies"
HUMAN_ICON = "/Game/Pal/Texture/PalIcon/Normal/T_MadeUpHuman.T_MadeUpHuman"
BOSS_ICON = "/Game/Pal/Texture/PalIcon/NPC/T_BOSS_MadeUpHuman.T_BOSS_MadeUpHuman"
KATANA_ICON = WEAPON_ICON.replace("_Bat.", "_Katana.")

# The rows of the table of the icons that have no path in some archives: that of the first Pal, one of a Pal whose
# species also has an icon, and that of a human.
ROWS_WITHOUT_PATH = (PAL, RUSH_PAL, NUMBERED_HUMAN)

# How many characters of one archive have an icon whose picture is missing, more than an entry of the error log names.
MISSING_PICTURES = 12


# An archive for the tests of the icons, with the changed files, or without them where the content is none. It has a
# character for each way in which the app finds an icon: by a row of its own, without the additions to its name, by its
# species, by the table of the human bosses and by its weapon. One Pal and one human have none of these. The table of
# the icons also gets the rows of more icons, which replace those there.
def icons_archive(changes=(), more_icon_rows=None):
    columns = character_columns()
    types = structs(columns)
    pal, species, bat, katana = {"IsPal": 1}, *({column: CHOICE_NAMES.index(name)} for column, name in (
        ("Tribe", "Second"), ("Weapon", "MeleeWeapon"), ("Weapon", "Katana")))
    pals = {PAL: pal, SECOND_RAID_PAL: pal, RUSH_PAL: pal | species, PLAIN_PAL: pal}
    own_rows = [NUMBERED_HUMAN, BOSS_HUMAN, f"{BOSS_HUMAN}{QUEST_SUFFIX}"]
    humans = {**dict.fromkeys([HUMAN, *own_rows], {}), "MadeUpFighter": bat, "MadeUpSwordsman": katana}
    icons = {PAL: PAL_ICON, "Second": SPECIES_ICON, **dict.fromkeys(own_rows, HUMAN_ICON)}
    icon_rows = {name: {"Path": icon} for name, icon in icons.items()} | (more_icon_rows or {})
    tables = [
        (ARCHIVE["MonsterTable"], CHARACTER_ROW, pals),
        (ARCHIVE["HumanTable"], CHARACTER_ROW, humans),
        (ASSETS["CharacterIconTable"], PATH_ROW, icon_rows),
        (ASSETS["BossNpcIconTable"], PATH_ROW, {BOSS_HUMAN: {"Path": BOSS_ICON}}),
    ]
    pictures = picture_files(KATANA_ICON, *map(package_path, (SPECIES_ICON, HUMAN_ICON, BOSS_ICON)))
    return archive_of({**made_up_files(GAME_VERSION, columns, {}), **pictures,
        **dict(table_at(types, *rows) for rows in tables), **dict(changes)})


# The path of the table of the icons with its package, whose second row uses a column that the mapping file lacks.
def damaged_icon_table():
    types = structs({})
    types[PATH_ROW][NEW_COLUMN] = NUMBER
    icon = {"Path": PAL_ICON}
    return table_at(types, ASSETS["CharacterIconTable"], PATH_ROW, {PAL: icon, "Later": {**icon, NEW_COLUMN: 1}})


# The changes that break the pictures of the archive for the tests of the icons: two are missing, one ends too early,
# one is no package, and one has a pixel format that the app does not read.
def broken_pictures():
    species, boss = package_path(SPECIES_ICON), package_path(BOSS_ICON)
    whole, _ = texture(object_name(boss), RED)
    return {
        package_path(HUMAN_ICON): None,
        KATANA_ICON: None,
        species: half_picture(species),
        WEAPON_ICON: NO_PACKAGE,
        boss: whole.replace(b"PF_DXT5", b"PF_DXT1"),
    }


# An archive with MISSING_PICTURES more Pals, whose rows in the table of the icons each lead to another missing picture.
def missing_pictures_archive():
    names = [f"{PAL}{number}" for number in range(MISSING_PICTURES)]
    paths = {name: {"Path": f"/Game/MadeUp/{name}.{name}"} for name in names}
    files = made_up_files(GAME_VERSION, character_columns(), dict.fromkeys(names, {"IsPal": 1}))
    return archive_of({**files, **dict([table_at(structs({}), ASSETS["CharacterIconTable"], PATH_ROW, paths)])})


# The changes that break what only the lists of the page need. The German table of the words cannot be read to its end,
# and the Japanese one is missing. The European Spanish one lacks the word for an alpha, and the English table with the
# word for a predator is missing. The picture of water is missing, that of fire ends too early, the widget leads to none
# of ice, and the symbol for an alpha is no package.
def broken_lists():
    types = structs({})
    types[TEXT_ROW][NEW_COLUMN] = NUMBER
    alpha = {"TextData": "none"}
    fire = package_path(element_picture("Fire"))
    return {
        **dict([table_at(types, localized_path("WordTable", "de"), TEXT_ROW,
            {WORDS["Alpha"]: alpha, "Later": {**alpha, NEW_COLUMN: 1}})]),
        ASSETS["WordTable"]: None,
        **dict(word_tables("es", left_out=("Alpha",))),
        localized_path("NamePrefixTextTable", "en"): None,
        **dict([element_widget([name for name in KNOWN_ELEMENTS if name != "Ice"])]),
        package_path(element_picture("Water")): None,
        fire: half_picture(fire),
        ASSETS["AlphaSymbol"]: NO_PACKAGE,
    }


# The changes that break the pictures of the kinds of work suitability and of the night: the widget leads to none of
# cooling, the picture of mining is missing, that of planting ends too early, and the symbol for the night is no
# package.
def broken_work_pictures():
    seeding = package_path(work_picture("Seeding"))
    return {
        **dict([work_widget([name for name in WORK_KINDS if name != "Cool"])]),
        package_path(work_picture("Mining")): None,
        seeding: half_picture(seeding),
        ASSETS["NightSymbol"]: NO_PACKAGE,
    }


# The columns of the character tables without two of those that only the lists need.
def columns_without_list_columns():
    left_out = ("ElementType2", work_column("Watering"))
    return {name: kind for name, kind in character_columns().items() if name not in left_out}


# An archive whose character tables lack these two columns, as its mapping file does, which does not list the element
# type of its only Pal either.
def archive_without_list_columns():
    columns = columns_without_list_columns()
    pal = {"IsPal": 1, "ElementType1": ELEMENT_NAMES.index(NEW_ELEMENT), work_column("MonsterFarm"): 1}
    return archive({**made_up_files(GAME_VERSION, character_columns(), {}), **dict([
        table_at(structs(columns), ARCHIVE["MonsterTable"], CHARACTER_ROW, {PAL: pal}),
        table_at(structs(columns), ARCHIVE["HumanTable"], CHARACTER_ROW, {HUMAN: {}}),
    ])})


# The columns of the character tables with one for the new kind of work suitability.
def columns_with_new_work():
    return {**character_columns(), work_column(NEW_WORK): NUMBER}


# An archive as after an update of the game with a new element type and a new kind of work suitability, which only
# NEW_PAL has. With words, both have one in every language but European Spanish, and a picture.
def new_values_archive(has_words):
    pal = {"IsPal": 1, "ElementType1": ELEMENT_NAMES.index(NEW_ELEMENT), "ElementType2": ELEMENT_NAMES.index("Fire"),
        work_column("Watering"): 1, work_column(NEW_WORK): 2}
    files = made_up_files(GAME_VERSION, columns_with_new_work(), {NEW_PAL: pal})

    if has_words:
        rows = {NEW_ELEMENT: element_row(NEW_ELEMENT), NEW_WORK: work_row(NEW_WORK)}
        files |= dict([element_widget([*KNOWN_ELEMENTS, NEW_ELEMENT]), work_widget([*WORK_KINDS, NEW_WORK]),
            *(table for folder in NAMES if folder != "es" for table in word_tables(folder, new_rows={
                row: {"TextData": word(name, folder)} for name, row in rows.items()}))])
        files |= picture_files(package_path(element_picture(NEW_ELEMENT)))
        files |= picture_files(package_path(work_picture(NEW_WORK)), has_empty_edge=True)

    return archive(files)


# The folder in an archive, or none for Japanese, of each language whose folder has another name than its code.
GAME_LANGUAGES = constants("GameLanguages")
OTHER_FOLDERS = {
    GAME_LANGUAGES["_japanese"]: None,
    GAME_LANGUAGES["_europeanSpanish"]: GAME_LANGUAGES["_europeanSpanishFolder"],
    GAME_LANGUAGES["_latinAmericanSpanish"]: GAME_LANGUAGES["_latinAmericanSpanishFolder"],
}


# The folder of each language of the app in an archive, or none for Japanese, as GameLanguages.cs finds them.
def language_folders():
    codes = re.findall(r"^- \{code: ([\w-]+),", read(CORE / "Metadata" / "Languages.yml"), re.MULTILINE)
    return [OTHER_FOLDERS.get(code, code) for code in codes]


# The number of Pals in each cage of the large archive, about the mean of the areas of the real game.
LARGE_CAGE_PALS = 7


# An archive that passes the test and the loading and has as many areas and characters as the counts say. Each Pal has a
# name of its own in each language of the app and two element types. The bits of a number, which counts the Pals after
# PAL from 0, choose their kinds of work suitability. Most areas are cages with LARGE_CAGE_PALS Pals each, beside which
# stand one spawner and one egg. FILES leaves the archive out for the same reason as archive_with_icons.
def large_archive(area_count, character_count):
    pals = [PAL, *(f"{PAL}{number}" for number in range(2, character_count))]
    cages = {f"{number}_{place}": cage(pals[(number + place) % len(pals)], f"MadeUpField{number}")
        for number in range(2, area_count) for place in range(LARGE_CAGE_PALS)}
    files = made_up_files(GAME_VERSION, character_columns(), {pal: {"IsPal": 1,
        "ElementType1": 1 + number % len(KNOWN_ELEMENTS), "ElementType2": 1 + (number + 1) % len(KNOWN_ELEMENTS),
        **{work_column(kind): number >> place & 1 for place, kind in enumerate(WORK_KINDS)}}
        for number, pal in enumerate(pals[1:])})
    return archive(files | dict([
        table_at(structs({}), ASSETS["CapturedCageTable"], CAGE_ROW, cages),
        *(table_at(structs({}), localized_path("PalNameTextTable", folder), TEXT_ROW,
            {f"{PAL_TEXT_PREFIX}{pal}": {"TextData": f"{pal} in {folder}"} for pal in pals})
            for folder in language_folders()),
        *(table for folder in language_folders() for table in word_tables(folder)),
    ]))


# A mapping file with the columns of the character tables, or with all of them. It lacks the last ones, as many as the
# number says, and lists the element types of the names.
def made_up_mappings(missing=0, columns=None, elements=ELEMENT_NAMES):
    columns = list((columns or character_columns()).items())
    return mappings(structs(dict(columns[:len(columns) - missing])), {CHOICES: CHOICE_NAMES, ELEMENTS: elements,
        WORK_ENUM: WORK_NAMES})


# The function that gives the bytes of each file, by the name of the file.
FILES = {
    # Passes the test and the loading. Its settings file is compressed.
    ARCHIVE_FILE: made_up_archive,
    # That settings file before the compression.
    "settings.ini": lambda: settings(GAME_VERSION),
    # The same with another game version and a settings file that is not compressed.
    LATER_ARCHIVE_FILE: lambda: made_up_archive(LATER_VERSION),
    # Passes the test and the loading, which lasts because of the many Pals.
    "archive_many_pals.pak": lambda: made_up_archive(later_pals={f"MadeUpPal{number}": {"IsPal": 1,
        "ZukanIndex": number, "Hp": 70} for number in range(2, 10000)}),
    # As after an update of the game: another version, and a new column that only the row of the second Pal uses.
    UPDATED_ARCHIVE_FILE: lambda: made_up_archive(LATER_VERSION, {NEW_COLUMN: NUMBER},
        {"MadeUpLaterPal": {"IsPal": 1, NEW_COLUMN: 1}}),
    # Passes the test and the loading, and has areas of every kind.
    "archive_areas.pak": areas_archive,
    # Passes the test and the loading, and has a member for each group of areas and of characters.
    "archive_groups.pak": groups_archive,
    # Passes the test and the loading, and has what the choices of single areas and characters differ in.
    "archive_choices.pak": choices_archive,
    # Passes the test and the loading, and has far more nocturnal Pals than others.
    "archive_night.pak": night_archive,
    # Passes the test and the loading, and has each kind of character that the interface shows in a way of its own.
    "archive_kinds.pak": kinds_archive,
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
    "archive_updated_cages.pak": lambda: changed_archive(*cage_table(has_new_column=True)),
    # Pass the test and the loading, although the table of the European Spanish names of the Pals cannot be read to its
    # end or has no rows.
    "archive_damaged_names.pak": lambda: changed_archive(*damaged_name_table()),
    "archive_empty_names.pak": lambda: changed_archive(*table_at(structs({}), SPANISH_PAL_NAMES, TEXT_ROW, {})),
    # Passes the test and the loading, and its characters find their icons in every way.
    "archive_icons.pak": icons_archive,
    # The same as after an update of the game: the table of the icons is missing, cannot be read to its end, has no rows
    # or has no column with paths.
    "archive_without_icon_table.pak": lambda: icons_archive({ASSETS["CharacterIconTable"]: None}),
    "archive_damaged_icon_table.pak": lambda: icons_archive([damaged_icon_table()]),
    "archive_empty_icon_table.pak": lambda: icons_archive(
        [table_at(structs({}), ASSETS["CharacterIconTable"], PATH_ROW, {})]),
    "archive_icon_table_without_paths.pak": lambda: icons_archive(
        [table_at(structs({}), ASSETS["CharacterIconTable"], TEXT_ROW, {PAL: {"TextData": "none"}})]),
    # In the table of the icons, some rows have an empty path, or lack the column with the path.
    "archive_empty_icon_paths.pak": lambda: icons_archive(more_icon_rows=dict.fromkeys(ROWS_WITHOUT_PATH, {})),
    "archive_icon_rows_without_column.pak": lambda: icons_archive(more_icon_rows=dict.fromkeys(ROWS_WITHOUT_PATH)),
    # The table of the human bosses is missing.
    "archive_without_boss_icon_table.pak": lambda: icons_archive({ASSETS["BossNpcIconTable"]: None}),
    # Pictures are missing or cannot be read, first those of single characters and weapons, then the general ones.
    BROKEN_ICONS_ARCHIVE_FILE: lambda: icons_archive(broken_pictures()),
    "archive_without_general_icons.pak": lambda: icons_archive(
        dict.fromkeys([ASSETS["UnknownIcon"], ASSETS["CommonHumanIcon"]])),
    "archive_missing_pictures.pak": missing_pictures_archive,
    # Passes the test and the loading, although much of what only the lists of the page need is missing or damaged.
    BROKEN_LISTS_ARCHIVE_FILE: lambda: changed_archive_with(broken_lists()),
    # Pass the test and the loading with each other, although columns for the lists of the page are missing.
    "archive_without_list_columns.pak": archive_without_list_columns,
    "mappings_without_list_columns.usmap": lambda: made_up_mappings(columns=columns_without_list_columns(),
        elements=(NO_VALUE, *KNOWN_ELEMENTS)),
    # Pass the test and the loading with the mapping file after them, and have an element type and a kind of work
    # suitability that are new to the app, with or without words and pictures.
    "archive_new_values.pak": lambda: new_values_archive(has_words=True),
    "archive_new_values_without_words.pak": lambda: new_values_archive(has_words=False),
    "mappings_new_values.usmap": lambda: made_up_mappings(columns=columns_with_new_work()),
    # Passes the test and the loading, although the widget with the pictures of the element types is missing.
    "archive_without_element_widget.pak": lambda: changed_archive(ASSETS["ElementWidget"]),
    # The same for the kinds of work suitability, whose widget is missing or no package.
    "archive_without_work_widget.pak": lambda: changed_archive(ASSETS["WorkWidget"]),
    "archive_damaged_work_widget.pak": lambda: changed_archive(ASSETS["WorkWidget"], NO_PACKAGE),
    # Passes the test and the loading, although some pictures of the kinds and that of the night cannot be read.
    "archive_broken_work_pictures.pak": lambda: changed_archive_with(broken_work_pictures()),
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