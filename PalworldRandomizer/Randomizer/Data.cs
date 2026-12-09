using System.Globalization;
using System.IO;
using System.Text.RegularExpressions;
using CUE4Parse.UE4.Assets.Objects;
using CUE4Parse.UE4.Objects.UObject;
using PalworldRandomizer.Randomizer.PalSpawn;
using PalworldRandomizer.Serializer;

namespace PalworldRandomizer.Randomizer;

/// <summary>
/// Game data read from the game files by <see cref="Load(VfsFileProvider)"/>: character data, names, icons and the
/// vanilla spawn tables, held in the collections of the object it returns.
/// </summary>
public partial class Data {
    /// <summary>Dictionary of data for all characters.</summary>
    public Dictionary<string, CharacterData> PalData { get; private set; } = [];
    /// <summary>Dictionary of internal name to English text name.</summary>
    public Dictionary<string, string> PalName { get; private set; } = new(StringComparer.OrdinalIgnoreCase);
    /// <summary>Dictionary of internal name to name used in the spawn editor UI.</summary>
    public Dictionary<string, string> SimpleName { get; private set; } = [];
    /// <summary>List of possible keys used in the spawn editor UI.</summary>
    public List<string> SimpleNameValues { get; private set; } = [];
    /// <summary>Dictionary of icon file paths.</summary>
    public Dictionary<string, string> PalIcon { get; private set; } = new(StringComparer.OrdinalIgnoreCase);
    /// <summary>List of valid non-boss pals.</summary>
    public List<string> PalList { get; private set; } = [];
    /// <summary>Dictionary of non-boss to boss names.</summary>
    public Dictionary<string, string> BossName { get; private set; } = new(StringComparer.OrdinalIgnoreCase);
    /// <summary>List of valid tower boss names.</summary>
    public List<string> TowerBossNames { get; private set; } = [];
    /// <summary>List of special non-boss tower boss variants.</summary>
    public List<string> TowerNonBossNames { get; private set; } = [];
    /// <summary>List of valid raid boss names.</summary>
    public List<string> RaidBossNames { get; private set; } = [];
    /// <summary>List of valid predator boss names.</summary>
    public List<string> PredatorNames { get; private set; } = [];
    /// <summary>List of valid human boss names.</summary>
    public List<string> HumanBossNames { get; private set; } = [];
    /// <summary>Set of flying pal names.</summary>
    public HashSet<string> FlyingNames { get; private set; } = [];
    /// <summary>List of PIDF Rider pals.</summary>
    public List<string> PolicePalNames { get; private set; } = [];
    /// <summary>List of vanilla spawn groups with only one character.</summary>
    public Dictionary<string, List<SpawnEntry>> SoloEntries { get; private set; }
        = new(StringComparer.OrdinalIgnoreCase);
    /// <summary>List of vanilla boss spawn groups.</summary>
    public Dictionary<string, List<SpawnEntry>> BossEntries { get; private set; }
        = new(StringComparer.OrdinalIgnoreCase);
    /// <summary>List of vanilla spawn groups with more than one character.</summary>
    public List<SpawnEntry> GroupEntries { get; private set; } = [];
    /// <summary>Dictionary of filenames to spawn tables.</summary>
    public Dictionary<string, AreaData> AreaData { get; private set; } = [];
    /// <summary>List of valid Terraria monsters.</summary>
    public List<string> TerrariaMonsters { get; private set; } = [];
    /// <summary>List of valid Terraria boss monsters.</summary>
    public List<string> TerrariaMonstersBosses { get; private set; } = [];
    /// <summary>List of (non-boss) humans from the tower boss fights.</summary>
    public List<string> TowerHumanNames { get; private set; } = [];
    /// <summary>Filename of the first cage spawn in the spawn tables.</summary>
    public string FirstCage { get; private set; } = null!;
    /// <summary>Filename of the first egg spawn in the spawn tables.</summary>
    public string FirstEgg { get; private set; } = null!;
    /// <summary>Filename of the first boss spawn table.</summary>
    public string FirstBoss { get; private set; } = null!;
    /// <summary>Aggressive human names.</summary>
    public static string[] HumanNames { get; } = [
        "Believer_Bat",
        "Believer_CrossBow",
        "Believer_Fat_Cane",
        "Believer_Fat_GatlingGun",
        "FireCult_FlameThrower",
        "FireCult_Rifle",
        "FireCult_GrenadeLauncher",
        "FireCult_RocketLauncher",
        "FireCult_MissileLauncher",
        "Hunter_Bat",
        "Hunter_Fat_GatlingGun",
        "Hunter_FlameThrower",
        "Hunter_Grenade",
        "Hunter_Handgun",
        "Hunter_Rifle",
        "Hunter_RocketLauncher",
        "Hunter_Shotgun",
        "Hunter_MissileLauncher",
        "Hunter_GrenadeLauncher",
        "Hunter_LaserRifle",
        "Hunter_Katana",
        "Male_Scientist01_LaserRifle",
        "Scientist_FlameThrower",
        "Scientist_GrenadeLauncher",
        "Scientist_MissileLauncher",
        "Male_Soldier01_EnemyGroup",
        "Male_Soldier02_EnemyGroup",
        "Male_Soldier02_Invader",
        "Female_Soldier03_Invader",
        "Female_Soldier04_Invader",
        "Male_Ninja01",
        "Male_NinjaElite01",
        "Ninja_Grenade",
        "NinjaElite_Grenade",
        "Ninja_Bowgun",
        "NinjaElite_Bowgun",
        "Viking",
        "Viking_Elite",
        "Viking_Melee",
        "Viking_GrenadeLauncher",
        "Viking_RocketLauncher",
        "Police_Invader_Katana",
        "Police_Invader_LaserRifle",
        "Police_Invader_GrenadeLauncher",
        "Police_Invader_FlameThrower",
        "Police_Invader_RocketLauncher",
        "Police_Invader_MissileLauncher",
        "Police_Invader_CrossBow",
        "Police_Invader_Handgun",
        "Police_Invader_Shotgun",
        "Police_Invader_Rifle",
        "Female_Kunoichi01",
        "Female_SurveyGirl04",
    ];
    /// <summary>Regular police (PIDF) names.</summary>
    public static string[] PoliceNames { get; } = [
        "Police_Handgun",
        "Police_Rifle",
        "Police_Shotgun",
        "Police_BowGun",
    ];
    /// <summary>Guard names.</summary>
    public static string[] GuardNames { get; } = [
        "Guard_Rifle",
        "Guard_Shotgun",
        "Male_DarkTrader01",
        "Male_DarkTrader02",
        "Yamishima_guide5",
        "Escort_PalTamer01",
        "Escort_Warrior01",
        "Reward_BossDefeat",
        "Reward_Paldex",
        "Reward_Paldex_v02",
        "Reward_PalCaptureCount",
        "Reward_PalCaptureCount_v02",
        "Reward_Food",
    ];
    /// <summary>Names of item merchants.</summary>
    public static string[] TraderNames { get; } = [
        "SalesPerson",
        "SalesPerson_Desert",
        "SalesPerson_Desert2",
        "SalesPerson_Volcano",
        "SalesPerson_Volcano2",
        "SalesPerson_Wander",
        "CaravanLeader01",
        "CaravanLeader02",
        "CaravanLeader03",
        "Male_Trader01_v04",
        "Male_Trader01_v05",
        "Male_Trader01_v06",
        "Male_Trader01_v07",
        "Male_Trader01_v08",
        "Male_Trader01_v09",
        "Male_Trader01_v10",
        "Male_Trader01_v11",
        "Male_Trader01_v12",
        "Male_Trader01_v13",
        "Male_Trader01_v14",
        "Male_Trader01_v15",
        "Male_Trader01_v16",
        "Male_Trader01_v17",
        "Male_Trader01_v18",
        "Male_Trader01_v19",
        "Male_Trader01_v20",
        "Male_Trader01_v21",
        "Male_Trader01_v22",
        "Male_Trader01_v23",
        "Male_Trader01_v24",
        "Male_Trader01_v25",
        "NPC_Dungeon_Shop",
    ];
    /// <summary>Names of Pal merchants.</summary>
    public static string[] PalTraderNames { get; } = [
        "PalDealer",
        "PalDealer_Desert",
        "PalDealer_Volcano",
        "RandomEventShop",
    ];
    /// <summary>Names of humans with unique effects.</summary>
    public static string[] SpecialNames { get; } = [
        "PalPassive_Doctor",
        //"Visitor_Recruiter", // broken
    ];
    /// <summary>Names of various humans that don't do anything special.</summary>
    public static string[] UselessHumanNames { get; } = [
        "Male_Kigurumi01_v01",
        "Male_Police_old",
        "Female_Presenter01",
        "Visitor_Hunter_Rifle",
        "Female_Nomad01_v01",
        "Female_Nomad01_v02",
        "Female_Nomad01_v03",
        "Female_Nomad01_v04",
        "Female_Nomad01_v05",
        "Female_Farmer01_v01",
        "Female_Farmer01_v02",
        "Female_Farmer01_v03",
        "Female_Farmer01_v04",
        "Female_Farmer01_v05",
        "Female_Ranger01_v01",
        "Female_Ranger01_v02",
        "Female_Ranger01_v03",
        "Female_Ranger01_v04",
        "Female_Ranger01_v05",
        "Male_Scholar01_v01",
        "Male_Scholar01_v02",
        "Male_Scholar01_v03",
        "Male_Scholar01_v04",
        "Male_Scholar01_v05",
        "Male_Breeder01_v01",
        "Male_Breeder01_v02",
        "Male_Breeder01_v03",
        "Male_Breeder01_v04",
        "Male_Breeder01_v05",
        "Female_SurveyGirl01",
        "Female_SurveyGirl02",
        "Female_SurveyGirl03",
        "Female_SurveyWoman01",
        "Female_SurveyWoman02",
        "Male_SurveyMan01",
        "Male_SurveyMan02",
        "Male_SurveyMan03",
        "Male_StrongOldMan01",
        "Male_StrongOldMan02",
        "Help01",
        "Help02",
        "Help03",
        "Help04",
        "Female_Soldier01",
        "Female_Soldier02",
        "Female_Soldier03",
        "Female_Soldier04",
        "Male_Soldier01",
        "Male_Soldier02",
        "Male_Soldier03",
        "Male_Soldier04",
    ];
    /// <summary>Names of generic villager NPCs.</summary>
    public static string[] VillagerNames { get; } = [
        "Female_DesertPeople02",
        "Male_DesertPeople01",
        "Female_DTairikuPeople01_v01",
        "Male_DTairikuPeople01_v01",
        "Female_People02",
        "Male_People02",
        "Female_People03",
        "Male_People03",
        "Female_SakurajimaPeople01",
        "Male_SakurajimaPeople01",
        "Female_SnowPeople01",
        "Male_SnowPeople01",
        "Female_SorajimaPeople01",
        "Male_SorajimaPeople01",
        "Female_TenrakuPeople01",
        "Male_TenrakuPeople01",
        "Female_WorldTreePeople01",
        "Male_WorldTreePeople01",
        "MobuCitizen",
        "MobuCitizen_Male",
        "MobuVillager",
    ];

    /// <summary>
    /// Matches a character key. The <c>name</c> group holds the key without a <c>Quest_</c> prefix and without a
    /// numeric, <c>_Flower</c>, <c>_MAX</c> or <c>_Oilrig</c> suffix. The icon table lookup uses that key, without
    /// the part up to and including its first <c>_</c> for a boss or summon pal.
    /// </summary>
    [GeneratedRegex("^(Quest(_[^_]+)?_)?(?<name>.+?)(_[0-9]+(_.+)?|_Flower|_MAX|_Oilrig)?$",
        RegexOptions.IgnoreCase | RegexOptions.ExplicitCapture)]
    private static partial Regex resourceKeyRegex();

    /// <summary>Matches the asset path of an egg spawner (<c>bp_palmapobjectspawner_palegg_*.uasset</c>).</summary>
    [GeneratedRegex(@"^Pal/Content/Pal/Blueprint/MapObject/Spawner/bp_palmapobjectspawner_palegg_.+?\.uasset$")]
    private static partial Regex PalEggSpawnSheetsRegex();

    /// <summary>
    /// Matches the character names of the flying species, with an optional prefix and an optional suffix of one
    /// <c>_</c> part.
    /// </summary>
    [GeneratedRegex("^(.+?_)?(HawkBird|Eagle|BirdDragon|ThunderBird|RedArmorBird|HadesBird|Suzaku|Horus|"
        + "YakushimaMonster002|YakushimaMonster003|YakushimaBoss001|GhostDragon|BlueSkyDragon)(_[^_]+)?$",
        RegexOptions.IgnoreCase | RegexOptions.ExplicitCapture)]
    private static partial Regex FlyingPalNameRegex();

    /// <summary>Creates game data with empty collections, for <see cref="Load(VfsFileProvider)"/> to fill.</summary>
    private Data() { }

    /// <summary>
    /// Creates a <see cref="Data"/>, reads the character tables, names, icons and every vanilla spawn table (pal
    /// spawners, human boss spawners, cages and egg spawners) from the game files into its collections and returns
    /// it. Icon textures are saved as PNG files when the file is missing or the game version changed.
    /// </summary>
    public static Data Load(VfsFileProvider fileProvider) {
        Data data = new();

        data.ReadCharacters(fileProvider);

        ReadNameTables(fileProvider, out var palNames, out var humanNames, out var bossNPCIcons, out var palIcons,
            out string unknownIconPath, out string commonHumanIconPath, out var weapons, out var humanNameFixes);

        foreach ((string key, var value) in data.PalData) {
            if (value.IsPal) {
                data.ClassifyPal(key, value, fileProvider, palNames, palIcons, unknownIconPath);
            } else {
                data.ClassifyHuman(key, value, fileProvider, humanNames, humanNameFixes, bossNPCIcons, palIcons,
                    unknownIconPath, weapons, commonHumanIconPath);
            }
        }

        data.PalName["RowName"] = "<None>";
        data.SimpleName["<None>"] = "RowName";
        data.SimpleName.Remove("RowName");
        data.SimpleNameValues = [.. data.SimpleName.Keys];
        data.SimpleNameValues.Sort();

        var spawnerList = ((IEnumerable<string?>)
            [.. fileProvider.LoadDataTableSoftObject(
                "Pal/Content/Pal/DataTable/Spawner/DT_PalSpawnerPlacement.uasset").Values,
            .. fileProvider.LoadDataTableSoftObject(
                "Pal/Content/Pal/DataTable/Dungeon/DT_DungeonEnemySpawnDataTable.uasset").Values])
            .Distinct()
            .Select(value => value is string path ? VfsFileProvider.SoftPathToHardPath(path) : null)
            .Order();

        List<AreaData> palAreas = [];

        foreach (string? path in spawnerList) {
            data.ReadSpawner(path, fileProvider, palAreas);
        }

        palAreas.Sort(PalSpawn.AreaData.AreaSortFunc);
        data.AreaData = palAreas.ToDictionary(x => x.Filename, x => x);

        string firstAreaName = "BP_PalSpawner_Sheets_green_A.uasset";
        data.AreaData[firstAreaName].MinLevel = data.AreaData[firstAreaName].SpawnEntries[0].SpawnList[0].MinLevel;
        data.AreaData[firstAreaName].MaxLevel = data.AreaData[firstAreaName].SpawnEntries[0].SpawnList[0].MaxLevel;

        data.FirstBoss = data.AreaData.Values.Where(x => x.IsBoss).Min(x => x.Filename)!;

        data.ReadCages(fileProvider);

        data.ReadEggs(fileProvider);

        return data;
    }

    /// <summary>
    /// Reads the pal and the human character tables into <see cref="PalData"/>, keyed by row name with case ignored,
    /// and adds a <c>RowName</c> entry built from the first pal row: a pal with a Zukan index of -1, no name text ID
    /// and no boss flag.
    /// </summary>
    private void ReadCharacters(VfsFileProvider fileProvider) {
        var palDataAsset = fileProvider.LoadDataTable(
            "Pal/Content/Pal/DataTable/Character/DT_PalMonsterParameter.uasset");
        var humanDataAsset = fileProvider.LoadDataTable(
            "Pal/Content/Pal/DataTable/Character/DT_PalHumanParameter.uasset");

        PalData = ((IEnumerable<KeyValuePair<string, CharacterData>>)
            [.. CreateReferencePairs(palDataAsset), .. CreateReferencePairs(humanDataAsset)])
            .ToDictionary(StringComparer.OrdinalIgnoreCase);

        PalData["RowName"] = new CharacterData(palDataAsset.First().Value.Properties) {
            IsPal = true,
            ZukanIndex = -1,
            OverrideNameTextID = null,
            IsBoss = false
        };
    }

    /// <summary>
    /// Pairs the text of each row name of <paramref name="rowMap"/> with a new <see cref="CharacterData"/> built from
    /// the row's properties.
    /// </summary>
    private static IEnumerable<KeyValuePair<string, CharacterData>> CreateReferencePairs(
        Dictionary<FName, FStructFallback> rowMap) =>
        rowMap.Select(keyValuePair => new KeyValuePair<string, CharacterData>(
            $"{keyValuePair.Key.Text}", new(keyValuePair.Value.Properties)));

    /// <summary>
    /// Reads the English pal and human name tables and the boss NPC and character icon tables, saves the unknown icon
    /// and the common human icon as PNG files, and sets up the weapon icon path of each weapon type and the names of
    /// six human bosses.
    /// </summary>
    private static void ReadNameTables(VfsFileProvider fileProvider, out Dictionary<string, string?> palNames,
        out Dictionary<string, string?> humanNames, out Dictionary<string, string?> bossNPCIcons,
        out Dictionary<string, string?> palIcons, out string unknownIconPath, out string commonHumanIconPath,
        out Dictionary<string, string> weapons, out Dictionary<string, string> humanNameFixes) {
        palNames = fileProvider.LoadDataTableText(
            "Pal/Content/L10N/en/Pal/DataTable/Text/DT_PalNameText_Common.uasset");
        humanNames = fileProvider.LoadDataTableText(
            "Pal/Content/L10N/en/Pal/DataTable/Text/DT_HumanNameText_Common.uasset");
        bossNPCIcons = fileProvider.LoadDataTableSoftObject(
            "Pal/Content/Pal/DataTable/Character/DT_PalBossNPCIcon.uasset");
        palIcons = fileProvider.LoadDataTableSoftObject(
            "Pal/Content/Pal/DataTable/Character/DT_PalCharacterIconDataTable.uasset");

        unknownIconPath = fileProvider.SaveTexturePng(
            "Pal/Content/Pal/Texture/UI/Main_Menu/T_icon_unknown.uasset", UAssetData.PalIconPath(),
            fileProvider.GameVersionUpdated);

        commonHumanIconPath = fileProvider.SaveTexturePng(
            "Pal/Content/Pal/Texture/PalIcon/Normal/T_CommonHuman_icon_normal.uasset", UAssetData.PalIconPath("Human"),
            fileProvider.GameVersionUpdated);

        weapons = new Dictionary<string, string> {
            { "AssaultRifle", UAssetData.WeaponIconPath("T_itemicon_Weapon_AssaultRifle_Default1.png") },
            { "Handgun", UAssetData.WeaponIconPath("T_itemicon_Weapon_HandGun_Default.png") },
            { "Shotgun", UAssetData.WeaponIconPath("T_itemicon_Weapon_PumpActionShotgun.png") },
            { "RocketLauncher", UAssetData.WeaponIconPath("T_itemicon_Weapon_Launcher_Default.png") },
            { "MeleeWeapon", UAssetData.WeaponIconPath("T_itemicon_Weapon_Bat.png") },
            { "ThrowObject", UAssetData.WeaponIconPath("T_itemicon_Weapon_FragGrenade.png") },
            { "FlameThrower", UAssetData.WeaponIconPath("T_itemicon_Weapon_FlameThrower_Default.png") },
            { "GatlingGun", UAssetData.WeaponIconPath("T_itemicon_Weapon_GatlingGun.png") },
            { "BowGun", UAssetData.WeaponIconPath("T_itemicon_Weapon_BowGun.png") },
            { "LaserRifle", UAssetData.WeaponIconPath("T_itemicon_Weapon_LaserRifle.png") },
            { "MissileLauncher", UAssetData.WeaponIconPath("T_itemicon_Weapon_GuidedMissileLauncher.png") },
            { "GrenadeLauncher", UAssetData.WeaponIconPath("T_itemicon_Weapon_GrenadeLauncher.png") },
            { "Katana", UAssetData.WeaponIconPath("T_itemicon_Weapon_Katana.png") },
            { "GiantClub", UAssetData.WeaponIconPath("T_itemicon_Weapon_Bat.png") },
        };

        humanNameFixes = new()
        {
            //{ "GrassBoss", "Zoe" },
            { "ForestBoss", "Lily" },
            { "ElectricBoss", "Axel" },
            { "DesertBoss", "Marcus" },
            { "SnowBoss", "Victor" },
            { "SakurajimaBoss", "Saya" },
            { "VikingBoss", "Bjorn" },
        };
    }

    /// <summary>
    /// Sorts the pal <paramref name="key"/> by the prefix and suffix of its name: adds its display name, adds it to
    /// the pal, Terraria, tower, police, boss and flying lists that fit it, adds its simple name unless it is a plain
    /// boss, and adds its icon.
    /// </summary>
    private void ClassifyPal(string key, CharacterData value, VfsFileProvider fileProvider,
        Dictionary<string, string?> palNames, Dictionary<string, string?> palIcons, string unknownIconPath) {
        bool isTowerBoss = key.StartsWith("GYM_", StringComparison.OrdinalIgnoreCase);
        bool isRaidBoss = key.StartsWith("RAID_", StringComparison.OrdinalIgnoreCase);
        bool isPredator = key.StartsWith("PREDATOR_", StringComparison.OrdinalIgnoreCase);
        bool isBoss = key.StartsWith("BOSS_", StringComparison.OrdinalIgnoreCase)
            || isTowerBoss || isRaidBoss || isPredator;
        bool isSummon = key.StartsWith("SUMMON_", StringComparison.OrdinalIgnoreCase);
        bool isOilrig = key.EndsWith("_Oilrig", StringComparison.OrdinalIgnoreCase);
        bool isQuest = key.StartsWith("Quest_", StringComparison.OrdinalIgnoreCase)
            || key.EndsWith("_Quest", StringComparison.OrdinalIgnoreCase)
            || key.EndsWith("_Quest_Friend", StringComparison.OrdinalIgnoreCase)
            || key.EndsWith("_Quest_Enemy", StringComparison.OrdinalIgnoreCase);
        bool isTower = key.EndsWith("_Tower", StringComparison.OrdinalIgnoreCase);
        bool isPolice = key.StartsWith("POLICE_", StringComparison.OrdinalIgnoreCase);

        PalDisplayName(key, value, isBoss, palNames);

        if (value.ZukanIndex > 0 && !isSummon && !isOilrig && !isQuest && !isTower
            && key != "WorldTreeDragon") {
            PalList.Add(key);
        } else if (!isRaidBoss && key.Contains("Yakushima")) {
            if (isBoss) {
                TerrariaMonstersBosses.Add(key);
            } else {
                TerrariaMonsters.Add(key);
            }
        } else if (key.EndsWith("_Otomo", StringComparison.OrdinalIgnoreCase) && !isBoss) {
            TowerNonBossNames.Add(key);
        } else if (isPolice) {
            PolicePalNames.Add(key);
        }

        AddBossNames(key, isBoss, isTowerBoss, isRaidBoss, isPredator, isQuest);

        PalIconCheck(key, value, fileProvider, palIcons, unknownIconPath,
            (isBoss || isSummon) && !key.EndsWith("_Otomo"));

        if (FlyingPalNameRegex().IsMatch(key)) {
            FlyingNames.Add(key);
        }
    }

    /// <summary>
    /// Adds the display name of the pal <paramref name="key"/> to <see cref="PalName"/>: its name text, found by
    /// <see cref="CharacterData.OverrideNameTextID"/> or else by <c>PAL_NAME_</c> and the key, with double spaces made
    /// single and trimmed. A missing name, <c>-</c> or <c>Unidentified Pal</c> gives the key, for a boss without the
    /// part up to its first <c>_</c>.
    /// </summary>
    private void PalDisplayName(string key, CharacterData value, bool isBoss,
        Dictionary<string, string?> palNames) {
        string nameString;

        if (value.OverrideNameTextID is string textId && palNames.TryGetValue(textId, out string? name)
            && name is not null) {
            nameString = name;
        } else if (palNames.TryGetValue($"PAL_NAME_{key}", out string? nameFallback)
            && nameFallback is not null) {
            nameString = nameFallback;
        } else {
            nameString = "en_text";
        }

        if (nameString is "-" or "Unidentified Pal") {
            nameString = "en_text";
        }

        while (nameString.Contains("  ")) {
            nameString = nameString.Replace("  ", " ");
        }

        PalName.Add(key,
            (nameString == "en_text" ? (isBoss ? key[(key.IndexOf('_') + 1)..] : key) : nameString).Trim());
    }

    /// <summary>
    /// For a pal <paramref name="key"/> that is not a boss, or is a tower, raid or predator boss: adds it to the boss
    /// tables by <see cref="AddToBossTables"/> unless it is a quest pal, and adds its simple name to
    /// <see cref="SimpleName"/>.
    /// </summary>
    private void AddBossNames(string key, bool isBoss, bool isTowerBoss, bool isRaidBoss, bool isPredator,
        bool isQuest) {
        if (!isBoss || isTowerBoss || isRaidBoss || isPredator) {
            if (!isQuest) {
                AddToBossTables(key, isBoss, isTowerBoss, isPredator);
            }

            SimpleName.Add(SimpleNameOf(new SpawnData(key)), key);
        }
    }

    /// <summary>
    /// For a pal that is not a boss, other than <c>WorldTreeDragon</c> and <c>KingWhale</c>, records the key of its
    /// <c>BOSS_</c> variant in <see cref="BossName"/> when one exists. Every other key, a boss or
    /// <c>WorldTreeDragon</c> or <c>KingWhale</c>, goes to <see cref="TowerBossNames"/> when it is a tower boss, else
    /// to <see cref="PredatorNames"/> when it is a predator, else to <see cref="RaidBossNames"/>, each without the
    /// variants that its condition leaves out.
    /// </summary>
    private void AddToBossTables(string key, bool isBoss, bool isTowerBoss, bool isPredator) {
        if (!isBoss && key is not "WorldTreeDragon" and not "KingWhale") {
            if (PalData.Keys.FirstOrDefault(
                k => k.Equals($"BOSS_{key}", StringComparison.OrdinalIgnoreCase)) is string bossKey) {
                BossName.Add(key, bossKey);
            }
        } else if (isTowerBoss) {
            // TODO: Change to regex
            if (!key.EndsWith("_2") && !key.EndsWith("_2_Avatar") && !key.EndsWith("_2_Servant")
                && !key.EndsWith("_Otomo")) {
                TowerBossNames.Add(key);
            }
        } else if (isPredator) {
            PredatorNames.Add(key);
        } else {
            // Moon Lord and True Eye of Cthulhu do not work
            if (!key.EndsWith("_2") && !key.StartsWith("RAID_YakushimaBoss002")
                && key != "RAID_YakushimaBoss001_Green") {
                RaidBossNames.Add(key);
            }
        }
    }

    /// <summary>
    /// Sorts the human <paramref name="key"/>: adds its simple name and its display name (its name text, a fixed name
    /// from <paramref name="humanNameFixes"/> or <c>-</c>), adds a <c>BOSS_</c> human to <see cref="HumanBossNames"/>
    /// with its NPC icon and gives any other human its icon by <see cref="PalIconCheck"/>, gives a human still without
    /// an icon its weapon's icon or the common human icon, and adds a name that ends in <c>Boss</c> to
    /// <see cref="TowerHumanNames"/>.
    /// </summary>
    private void ClassifyHuman(string key, CharacterData value, VfsFileProvider fileProvider,
        Dictionary<string, string?> humanNames, Dictionary<string, string> humanNameFixes,
        Dictionary<string, string?> bossNPCIcons, Dictionary<string, string?> palIcons, string unknownIconPath,
        Dictionary<string, string> weapons, string commonHumanIconPath) {
        SimpleName.Add(key, key);

        if (value.OverrideNameTextID is string textId && humanNames.TryGetValue(textId, out string? name)
            && name is not null) {
            PalName.Add(key, name.Trim());
        } else {
            if (humanNameFixes.TryGetValue(key, out string? nameFix)) {
                PalName.Add(key, nameFix);
            } else {
                PalName.Add(key, "-");
            }
        }

        if (key.StartsWith("BOSS_", StringComparison.OrdinalIgnoreCase)) {
            HumanBossNames.Add(key);

            if (bossNPCIcons.TryGetValue(key, out string? foundPath) && foundPath != null) {
                string resourcePath = fileProvider.SaveTexturePng(
                    VfsFileProvider.SoftPathToHardPath(foundPath), UAssetData.NpcIconPath(),
                    fileProvider.GameVersionUpdated);
                PalIcon.Add(key, resourcePath);
            }
        } else {
            PalIconCheck(key, value, fileProvider, palIcons, unknownIconPath);
        }

        if (!PalIcon.ContainsKey(key)) {
            if (PalData[key].Weapon != null
                && weapons.TryGetValue(PalData[key].Weapon!, out string? weaponName)) {
                PalIcon.Add(key, weaponName);
            } else {
                PalIcon.Add(key, commonHumanIconPath);
            }
        }

        if (key.EndsWith("Boss")) {
            TowerHumanNames.Add(key);
        }
    }

    /// <summary>
    /// Adds the icon of <paramref name="key"/> to <see cref="PalIcon"/>. The icon is looked up in
    /// <paramref name="palIcons"/> by the key's resource name, without the part up to its first <c>_</c> when
    /// <paramref name="skipPrefix"/> is set. A found icon is saved as a PNG file when the game files hold it, and
    /// otherwise an icon file saved before is used, or the unknown icon. A pal with no icon in the table gets the
    /// unknown icon, and a human gets none.
    /// </summary>
    private void PalIconCheck(string key, CharacterData value, VfsFileProvider fileProvider,
        Dictionary<string, string?> palIcons, string unknownIconPath, bool skipPrefix = false) {
        string resourceKey = resourceKeyRegex().Match(key).Groups[1].Value;
        resourceKey = skipPrefix ? resourceKey[(resourceKey.IndexOf('_') + 1)..] : resourceKey;

        if (palIcons.TryGetValue(resourceKey, out string? foundPath) && foundPath != null
            && foundPath != "/Game/Pal/Texture/PalIcon/Normal/T_dummy_icon.T_dummy_icon") {
            string hardPath = VfsFileProvider.SoftPathToHardPath(foundPath);

            if (fileProvider.Files.ContainsKey(hardPath)) {
                string resourcePath = fileProvider.SaveTexturePng(hardPath,
                    UAssetData.PalIconPath(value.IsPal ? "" : "Human"),
                    fileProvider.GameVersionUpdated);
                PalIcon.Add(key, resourcePath);
            } else {
                string resourcePath = UAssetData.PalIconPath(Path.GetFileName(hardPath));

                if (File.Exists(resourcePath)) {
                    PalIcon.Add(key, resourcePath);
                } else {
                    PalIcon.Add(key, unknownIconPath);
                }
            }
        } else if (value.IsPal) {
            PalIcon.Add(key, unknownIconPath);
        }
    }

    /// <summary>
    /// Reads the spawn entries of the spawner asset at <paramref name="path"/> when it is a pal spawner or a human
    /// boss spawner, and adds its area by <see cref="AddArea"/>. Does nothing for a null path or another asset.
    /// </summary>
    private void ReadSpawner(string? path, VfsFileProvider fileProvider, List<AreaData> palAreas) {
        if (path is null) {
            return;
        }

        string filename = Path.GetFileName(path);

        var spawnEntries = filename switch {
            var x when x.StartsWith("BP_PalSpawner_", StringComparison.OrdinalIgnoreCase) =>
                new GameStruct(fileProvider, path).PalSpawnsToSpawnEntries(),
            var x when x.StartsWith("BP_MonoNPCSpawnerBossBase_", StringComparison.OrdinalIgnoreCase) =>
                new GameStruct(fileProvider, path).HumanBossMonoToSpawnEntries(),
            var x when x.StartsWith("BP_SquadNPCSpawnerBossBase_", StringComparison.OrdinalIgnoreCase) =>
                new GameStruct(fileProvider, path).HumanBossSquadToSpawnEntries(),
            _ => null,
        };

        if (spawnEntries is null) {
            return;
        }

        AddArea(filename, spawnEntries, palAreas);
    }

    /// <summary>
    /// Adds each of <paramref name="spawnEntries"/> whose first character is not <c>RowName</c> to the entry tables,
    /// and adds an area named <paramref name="filename"/> with all of them to <paramref name="palAreas"/>. The area's
    /// level range is the weighted average and spread of the day entries' levels, or of the night entries' levels
    /// when the day entries weigh nothing, and its night level range is that of the night entries when they weigh
    /// something. Then sets the area's flags.
    /// </summary>
    private void AddArea(string filename, IEnumerable<SpawnEntry> spawnEntries, List<AreaData> palAreas) {
        float averageLevel = 0;
        float levelRange = 0;
        float weightSum = 0;
        float nightAverageLevel = 0;
        float nightLevelRange = 0;
        float nightWeightSum = 0;

        foreach (SpawnEntry spawnEntry in spawnEntries) {
            if (spawnEntry.SpawnList[0].Name == "RowName") {
                continue;
            }

            AddToEntryTables(spawnEntry);

            if (spawnEntry.NightOnly) {
                nightAverageLevel += (float)(spawnEntry.SpawnList[0].MinLevel + spawnEntry.SpawnList[0].MaxLevel)
                    * spawnEntry.Weight / 2.0f;
                nightLevelRange += (float)(spawnEntry.SpawnList[0].MaxLevel - spawnEntry.SpawnList[0].MinLevel)
                    * spawnEntry.Weight;
                nightWeightSum += spawnEntry.Weight;
            } else {
                averageLevel += (float)(spawnEntry.SpawnList[0].MinLevel + spawnEntry.SpawnList[0].MaxLevel)
                    * spawnEntry.Weight / 2.0f;
                levelRange += (float)(spawnEntry.SpawnList[0].MaxLevel - spawnEntry.SpawnList[0].MinLevel)
                    * spawnEntry.Weight;
                weightSum += spawnEntry.Weight;
            }
        }

        var area = new AreaData([.. spawnEntries], filename);

        palAreas.Add(area);

        if (weightSum == 0) {
            averageLevel = nightAverageLevel;
            levelRange = nightLevelRange;
            weightSum = nightWeightSum;
        }

        area.MinLevel = Convert.ToInt32(averageLevel / weightSum - levelRange / 2.0f / weightSum);
        area.MaxLevel = Convert.ToInt32(averageLevel / weightSum + levelRange / 2.0f / weightSum);

        if (nightWeightSum != 0) {
            area.MinLevelNight = Convert.ToInt32(nightAverageLevel / nightWeightSum
                - nightLevelRange / 2.0f / nightWeightSum);
            area.MaxLevelNight = Convert.ToInt32(nightAverageLevel / nightWeightSum
                + nightLevelRange / 2.0f / nightWeightSum);
        }

        SetAreaFlags(area, filename);
    }

    /// <summary>
    /// Adds <paramref name="spawnEntry"/> to <see cref="SoloEntries"/> under its character's name when it spawns one
    /// character that is not a boss. Any other entry goes to <see cref="BossEntries"/> under its first character's name
    /// when that character is a boss whose name does not start with <c>PREDATOR_</c>, and to
    /// <see cref="GroupEntries"/> when that character is not a boss.
    /// </summary>
    private void AddToEntryTables(SpawnEntry spawnEntry) {
        if (spawnEntry.SpawnList.Count == 1 && !IsBoss(spawnEntry.SpawnList[0])) {
            if (!SoloEntries.TryGetValue(spawnEntry.SpawnList[0].Name, out List<SpawnEntry>? value)) {
                value = [];
                SoloEntries.Add(spawnEntry.SpawnList[0].Name, value);
            }

            value.Add(spawnEntry);
        } else if (IsBoss(spawnEntry.SpawnList[0])) {
            if (!spawnEntry.SpawnList[0].Name.StartsWith("PREDATOR_", StringComparison.OrdinalIgnoreCase)) {
                if (!BossEntries.TryGetValue(spawnEntry.SpawnList[0].Name, out List<SpawnEntry>? value)) {
                    value = [];
                    BossEntries.Add(spawnEntry.SpawnList[0].Name, value);
                }

                value.Add(spawnEntry);
            }
        } else {
            GroupEntries.Add(spawnEntry);
        }
    }

    /// <summary>
    /// Sets the boss flag of <paramref name="area"/> from its first spawn, its area type from the spawner name in
    /// <paramref name="filename"/>, its dungeon and all-area flags from words in <paramref name="filename"/>, and its
    /// only-humans and single-spawn flags from its entries. Throws for a spawner name of no known type.
    /// </summary>
    private void SetAreaFlags(AreaData area, string filename) {
        area.IsBoss = IsBoss(area.SpawnEntries[0].SpawnList[0]);
        area.AreaType = filename switch {
            var x when x.StartsWith("BP_PalSpawner_", StringComparison.OrdinalIgnoreCase) => AreaType.Pal,
            var x when x.StartsWith("BP_MonoNPCSpawnerBossBase_", StringComparison.OrdinalIgnoreCase) =>
                AreaType.HumanBossMono,
            var x when x.StartsWith("BP_SquadNPCSpawnerBossBase_", StringComparison.OrdinalIgnoreCase) =>
                AreaType.HumanBossSquad,
            var x => throw new Exception($"Unknown spawner type: '{x}'"),
        };
        area.IsInDungeon = filename.Contains("dungeon", StringComparison.OrdinalIgnoreCase);
        area.IsAllArea = filename.Contains("allarea", StringComparison.OrdinalIgnoreCase);
        area.IsOnlyHumans = !area.SpawnEntries
            .Exists(x => x.SpawnList.Exists(y => PalData[y.Name].IsPal && y.Name != "RowName"));
        area.IsSingleSpawn = !area.IsBoss
            && (area.SpawnEntries.Count(x => x.SpawnList[0].Name != "RowName") == 1
            || area.SpawnEntries
            .SelectMany(x => x.SpawnList.Select(y => y.Name).Where(z => z != "RowName"))
            .Distinct()
            .Count() == 1);
    }

    /// <summary>
    /// Reads the captured-cage table, sets <see cref="FirstCage"/> to the lowest cage filename and adds the cage areas
    /// to <see cref="AreaData"/>.
    /// </summary>
    private void ReadCages(VfsFileProvider fileProvider) {
        var cageData = ReadCageData(
            new GameStruct(fileProvider, "Pal/Content/Pal/DataTable/Character/DT_CapturedCagePal.uasset")
            .DataTable.Values);
        FirstCage = cageData.Values.Min(x => x.Filename)!;

        foreach (var keyPair in cageData) {
            AreaData.Add(keyPair.Key, keyPair.Value);
        }
    }

    /// <summary>
    /// Sets <see cref="FirstEgg"/> to the filename of the first egg spawner asset in path order, and adds an egg area
    /// for each egg spawner asset to <see cref="AreaData"/> in that order.
    /// </summary>
    private void ReadEggs(VfsFileProvider fileProvider) {
        var eggSpawnerList = fileProvider.Files.Keys.Where(x => PalEggSpawnSheetsRegex().IsMatch(x)).Order();

        FirstEgg = Path.GetFileName(eggSpawnerList.First());

        foreach (string path in eggSpawnerList) {
            string filename = Path.GetFileName(path);

            var spawnData = new GameStruct(fileProvider, path);

            AreaData.Add(filename, ReadEggData(filename, spawnData));
        }
    }

    /// <summary>
    /// Groups captured-cage rows into one cage area per <see cref="GameStruct.FieldName"/>, keyed by its simple name
    /// ("Cage:" plus the field name). Each row becomes a spawn group of one Pal whose weight is the row's float weight
    /// times ten, rounded. An area's level range comes from the first row of its field.
    /// </summary>
    private static Dictionary<string, AreaData> ReadCageData(IEnumerable<GameStruct> cagePalDataList) {
        Dictionary<string, AreaData> cageList = [];

        foreach (var cagePalData in cagePalDataList) {
            if (!cageList.TryGetValue($"Cage:{cagePalData.FieldName}", out AreaData? areaData)) {
                areaData = new([], cagePalData.FieldName!) {
                    AreaType = AreaType.Cage,
                    MinLevel = cagePalData.MinLevel,
                    MaxLevel = cagePalData.MaxLevel
                };
                cageList.Add(areaData.SimpleName, areaData);
            }

            areaData.SpawnEntries.Add(new() {
                Weight = Convert.ToInt32(cagePalData.Weight_F * 10),
                SpawnList = [new()
                {
                    Name = cagePalData.PalId_S,
                    MinLevel = cagePalData.MinLevel,
                    MaxLevel = cagePalData.MaxLevel
                }]
            });
        }

        return cageList;
    }

    /// <summary>
    /// Creates an egg area named <paramref name="filename"/> from an egg spawner's data, at level 1, with the spawner's
    /// respawn time and a lottery cooldown of 180.
    /// </summary>
    private static AreaData ReadEggData(string filename, GameStruct spawner) =>
        new([], filename) {
            AreaType = AreaType.Egg,
            MinLevel = 1,
            MaxLevel = 1,
            SpawnEntries = [.. spawner.PalEggsToSpawnEntries()],
            EggRespawnTime = spawner.RespawnTimeMinutesObtained,
            EggLotteryCooldown = 180
        };

    /// <summary>Returns a deep copy of every area in <see cref="AreaData"/>.</summary>
    public List<AreaData> AreaDataCopy() => [.. AreaData.Values.Select(area => area.Clone())];
    /// <summary>
    /// Compares each area of <paramref name="areaList"/> with the vanilla area of the same key in
    /// <see cref="AreaData"/> (the filename, with a <c>Cage:</c> prefix for a cage) and calls <paramref name="func"/>
    /// for each area that differs and <paramref name="elseFunc"/> for each that does not. An area differs when it has
    /// a different number of entries, when an entry differs in weight, night-only flag or number of spawns, or when a
    /// spawn differs in name (ignoring case), pal flag, level range or count range.
    /// </summary>
    public void AreaForEachIfDiff(List<AreaData> areaList, Action<AreaData>? func,
        Action<AreaData>? elseFunc = null) {
        foreach (AreaData area in areaList) {
            List<SpawnEntry> baseEntries = AreaData[area.IsCage ? $"Cage:{area.Filename}" : area.Filename].SpawnEntries;
            List<SpawnEntry> newEntries = area.SpawnEntries;

            if (baseEntries.Count != newEntries.Count
                || EntriesDiffer(baseEntries, newEntries)) {
                func?.Invoke(area);
            } else {
                elseFunc?.Invoke(area);
            }
        }
    }

    /// <summary>
    /// <see langword="true"/> when an entry of <paramref name="newEntries"/> differs from the entry at the same place
    /// in <paramref name="baseEntries"/> in its number of spawns, weight or night-only flag, or in a spawn by
    /// <see cref="SpawnListsDiffer"/>. Compares as many entries as <paramref name="baseEntries"/> holds.
    /// </summary>
    private bool EntriesDiffer(List<SpawnEntry> baseEntries, List<SpawnEntry> newEntries) {
        for (int i = 0; i < baseEntries.Count; ++i) {
            List<SpawnData> baseList = baseEntries[i].SpawnList;
            List<SpawnData> newList = newEntries[i].SpawnList;

            if (baseList.Count != newList.Count || baseEntries[i].Weight != newEntries[i].Weight
                || baseEntries[i].NightOnly != newEntries[i].NightOnly) {
                return true;
            }

            if (SpawnListsDiffer(baseList, newList)) {
                return true;
            }
        }

        return false;
    }

    /// <summary>
    /// <see langword="true"/> when a spawn of <paramref name="newList"/> differs from the spawn at the same place in
    /// <paramref name="baseList"/> in name (ignoring case), pal flag, level range or count range. Compares as many
    /// spawns as <paramref name="baseList"/> holds.
    /// </summary>
    private bool SpawnListsDiffer(List<SpawnData> baseList, List<SpawnData> newList) {
        for (int j = 0; j < baseList.Count; ++j) {
            if (!string.Equals(baseList[j].Name, newList[j].Name,
                    StringComparison.OrdinalIgnoreCase)
                || IsPal(baseList[j]) != IsPal(newList[j])
                || baseList[j].MinLevel != newList[j].MinLevel
                || baseList[j].MaxLevel != newList[j].MaxLevel
                || baseList[j].MinCount != newList[j].MinCount
                || baseList[j].MaxCount != newList[j].MaxCount) {
                return true;
            }
        }

        return false;
    }

    /// <summary>
    /// <see langword="true"/> if the character of <paramref name="spawnData"/> is a pal, <see langword="false"/> if it
    /// is a human, as recorded in <see cref="Data.PalData"/>.
    /// </summary>
    public bool IsPal(SpawnData spawnData) => PalData[spawnData.Name].IsPal;

    /// <summary>
    /// Matches a character name. The <c>prefix</c> group holds a <c>RAID_</c>, <c>PREDATOR_</c>, <c>SUMMON_</c> or
    /// <c>Quest_</c> prefix and the <c>suffix</c> group a variant suffix such as a number, <c>MAX</c>,
    /// <c>Oilrig</c>, <c>Otomo</c> or <c>Tower</c>; <see cref="ResolvedName(SpawnData)"/> shows both.
    /// </summary>
    [GeneratedRegex(
        "^(?<prefix>(RAID|PREDATOR|SUMMON|Quest(_[^_]+)?)_)?"
            + ".+?"
            + "(_(?<suffix>([0-9]+(_.+)?|MAX|Oilrig|Otomo|Hand_(Left|Right)"
            + "|Head|Tower|Quest(_(Friend|Enemy))?|BossRush)(_[0-9]+)?))?$",
        RegexOptions.IgnoreCase | RegexOptions.ExplicitCapture)]
    private static partial Regex nameSuffixRegex();

    /// <summary>
    /// The English display name of <paramref name="spawnData"/> from <see cref="Data.PalName"/>. For a pal it adds a
    /// flower to a <c>_Flower</c> variant, the base pal's name to a <c>POLICE_</c> variant, or else the name's prefix
    /// and suffix in parentheses, in title case with hyphens between the words.
    /// </summary>
    public string ResolvedName(SpawnData spawnData) {
        if (PalData[spawnData.Name].IsPal) {
            if (spawnData.Name.EndsWith("_Flower")) {
                return $"{PalName[spawnData.Name]}🌺";
            }

            if (spawnData.Name.StartsWith("POLICE_", StringComparison.OrdinalIgnoreCase)) {
                return $"{PalName[spawnData.Name]} ({PalName[spawnData.Name["POLICE_".Length..]]})";
            }

            Match match = nameSuffixRegex().Match(spawnData.Name);

            if (match.Groups["prefix"].Value.Length != 0 || match.Groups["suffix"].Value.Length != 0) {
                return $"{PalName[spawnData.Name]} ({CultureInfo.InvariantCulture.TextInfo.ToTitleCase(
                (
                    match.Groups["prefix"].Value + match.Groups["suffix"].Value
                ).Trim('_').Replace('_', ' ').ToLower()).Replace(' ', '-')})";
            }
        }

        return PalName[spawnData.Name];
    }
    /// <summary>
    /// The name of <paramref name="spawnData"/> shown in the spawn editor: <see cref="ResolvedName(SpawnData)"/> for a
    /// pal, <see cref="SpawnData.Name"/> for a human.
    /// </summary>
    public string SimpleNameOf(SpawnData spawnData)
        => IsPal(spawnData) ? ResolvedName(spawnData) : spawnData.Name;
    /// <summary>
    /// Whether the character of <paramref name="spawnData"/> is a boss variant, as recorded in
    /// <see cref="Data.PalData"/>.
    /// </summary>
    public bool IsBoss(SpawnData spawnData) => PalData[spawnData.Name].IsBoss;
    /// <summary>
    /// Returns the character name for <paramref name="name"/> with the boss flag <paramref name="isBoss"/>. For a pal
    /// whose boss flag differs from <paramref name="isBoss"/> that is the boss name from <see cref="Data.BossName"/>,
    /// or the name after the first <c>_</c>, if that character exists. In every other case it returns
    /// <paramref name="name"/>.
    /// </summary>
    public string NameForBossFlag(string name, bool isBoss) {
        if (!PalData[name].IsPal) {
            return name;
        }

        if (isBoss != PalData[name].IsBoss) {
            if (isBoss) {
                if (BossName.TryGetValue(name, out string? bossName)) {
                    return bossName;
                }
            } else if (PalData.ContainsKey(name[(name.IndexOf('_') + 1)..])) {
                return name[(name.IndexOf('_') + 1)..];
            }
        }

        return name;
    }
}