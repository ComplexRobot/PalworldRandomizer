namespace PalworldRandomizer.Core.PalworldDefinitions;

/// <summary>
/// Character names of the game that the engine sorts characters by, the display names it gives humans without a name
/// text, and the words of the game's time of day enum.
/// </summary>
public static class CharacterNames {
    /// <summary>Aggressive human names.</summary>
    public static IReadOnlyList<string> Humans { get; } = [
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
    public static IReadOnlyList<string> Police { get; } = [
        "Police_Handgun",
        "Police_Rifle",
        "Police_Shotgun",
        "Police_BowGun",
    ];
    /// <summary>Guard names.</summary>
    public static IReadOnlyList<string> Guards { get; } = [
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
    public static IReadOnlyList<string> Traders { get; } = [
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
    public static IReadOnlyList<string> PalTraders { get; } = [
        "PalDealer",
        "PalDealer_Desert",
        "PalDealer_Volcano",
        "RandomEventShop",
    ];
    /// <summary>Names of humans with unique effects.</summary>
    public static IReadOnlyList<string> SpecialHumans { get; } = [
        "PalPassive_Doctor",
        //"Visitor_Recruiter", // broken
    ];
    /// <summary>Names of various humans that don't do anything special.</summary>
    public static IReadOnlyList<string> UselessHumans { get; } = [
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
    public static IReadOnlyList<string> Villagers { get; } = [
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
    /// The display names of the human bosses that have no name text in the game, keyed by character name.
    /// </summary>
    public static IReadOnlyDictionary<string, string> HumanNameFixes { get; } = new Dictionary<string, string> {
        //{ "GrassBoss", "Zoe" },
        { "ForestBoss", "Lily" },
        { "ElectricBoss", "Axel" },
        { "DesertBoss", "Marcus" },
        { "SnowBoss", "Victor" },
        { "SakurajimaBoss", "Saya" },
        { "VikingBoss", "Bjorn" },
    }.AsReadOnly();

    /// <summary>The name of the pal <c>WorldTreeDragon</c>.</summary>
    public const string WorldTreeDragon = "WorldTreeDragon";
    /// <summary>The word that the names of the Terraria monsters contain.</summary>
    public const string TerrariaWord = "Yakushima";
    /// <summary>The start of the names of raid bosses that do not work.</summary>
    public const string BrokenRaidBossPrefix = "RAID_YakushimaBoss002";
    /// <summary>The name of a raid boss that does not work.</summary>
    public const string BrokenRaidBoss = "RAID_YakushimaBoss001_Green";
    /// <summary>The name of the pal <c>BlackCentaur</c> (Necromus).</summary>
    public const string BlackCentaur = "BlackCentaur";
    /// <summary>The name of the pal <c>WhiteDeer</c> (Celesdir).</summary>
    public const string WhiteDeer = "WhiteDeer";
    /// <summary>The name of the pal <c>NightFox</c>.</summary>
    public const string NightFox = "NightFox";
    /// <summary>The name of the flower variant of the pal <c>PlantSlime</c>.</summary>
    public const string FlowerPlantSlime = "PlantSlime_Flower";
    /// <summary>The word that the names of the heavy humans contain.</summary>
    public const string HeavyHumanWord = "Fat";

    /// <summary>The value of the character table's <c>Weapon</c> column for a flamethrower.</summary>
    public const string FlameThrowerWeapon = "FlameThrower";
    /// <summary>The value of the character table's <c>Weapon</c> column for a rocket launcher.</summary>
    public const string RocketLauncherWeapon = "RocketLauncher";
    /// <summary>The value of the character table's <c>Weapon</c> column for a missile launcher.</summary>
    public const string MissileLauncherWeapon = "MissileLauncher";
    /// <summary>The value of the character table's <c>Weapon</c> column for a grenade launcher.</summary>
    public const string GrenadeLauncherWeapon = "GrenadeLauncher";
    /// <summary>The value of the character table's <c>Weapon</c> column for a gatling gun.</summary>
    public const string GatlingGunWeapon = "GatlingGun";

    /// <summary>The value <c>Kill_All</c> of the character table's <c>AIResponse</c> column.</summary>
    public const string KillAllResponse = "Kill_All";
    /// <summary>The value <c>Warlike</c> of the character table's <c>AIResponse</c> column.</summary>
    public const string WarlikeResponse = "Warlike";
    /// <summary>The value <c>Boss</c> of the character table's <c>AIResponse</c> column.</summary>
    public const string BossResponse = "Boss";

    /// <summary>The value of a spawn group's <c>OnlyTime</c> that limits it to the night.</summary>
    public const string Night = "Night";
    /// <summary>The value of a spawn group's <c>OnlyTime</c> that sets no limit.</summary>
    public const string AnyTime = "Undefined";
    /// <summary><see cref="Night"/> with the name of its enum <c>EPalOneDayTimeType</c>.</summary>
    public const string QualifiedNight = "EPalOneDayTimeType::Night";
}