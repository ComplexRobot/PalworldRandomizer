namespace PalworldRandomizer.Core.PalworldDefinitions;

/// <summary>
/// Paths and file names of the game's assets that the engine reads after the game files are opened. The paths of
/// the character tables are in <see cref="GameArchive"/>.
/// </summary>
public static class AssetPaths {
    /// <summary>The path of the table of the spawners placed in the world.</summary>
    public const string SpawnerPlacementTable = "Pal/Content/Pal/DataTable/Spawner/DT_PalSpawnerPlacement.uasset";
    /// <summary>The path of the table of the spawners in dungeons.</summary>
    public const string DungeonSpawnerTable =
        "Pal/Content/Pal/DataTable/Dungeon/DT_DungeonEnemySpawnDataTable.uasset";
    /// <summary>The path of the English table of the pal names.</summary>
    public const string PalNameTextTable = "Pal/Content/L10N/en/Pal/DataTable/Text/DT_PalNameText_Common.uasset";
    /// <summary>The path of the English table of the human names.</summary>
    public const string HumanNameTextTable = "Pal/Content/L10N/en/Pal/DataTable/Text/DT_HumanNameText_Common.uasset";
    /// <summary>The path of the table of the boss NPC icons.</summary>
    public const string BossNpcIconTable = "Pal/Content/Pal/DataTable/Character/DT_PalBossNPCIcon.uasset";
    /// <summary>The path of the table of the character icons.</summary>
    public const string CharacterIconTable = "Pal/Content/Pal/DataTable/Character/DT_PalCharacterIconDataTable.uasset";
    /// <summary>The path of the table of the pals in cages.</summary>
    public const string CapturedCageTable = "Pal/Content/Pal/DataTable/Character/DT_CapturedCagePal.uasset";
    /// <summary>The path of the texture of the unknown icon.</summary>
    public const string UnknownIcon = "Pal/Content/Pal/Texture/UI/Main_Menu/T_icon_unknown.uasset";
    /// <summary>The path of the texture of the common human icon.</summary>
    public const string CommonHumanIcon = "Pal/Content/Pal/Texture/PalIcon/Normal/T_CommonHuman_icon_normal.uasset";
    /// <summary>The soft object path of the placeholder icon that the character icon table holds for no icon.</summary>
    public const string DummyIcon = "/Game/Pal/Texture/PalIcon/Normal/T_dummy_icon.T_dummy_icon";
    /// <summary>The file name of the pal spawner whose first spawn gives the level range of its area.</summary>
    public const string FirstFieldSpawner = "BP_PalSpawner_Sheets_green_A.uasset";
    /// <summary>The file name of the <c>SheepBall</c> pal spawner of the starting area.</summary>
    public const string SheepBallSpawner = "BP_PalSpawner_Sheets_green_A_SheepBall.uasset";
    /// <summary>The name of the table of the pals in cages.</summary>
    public const string CapturedCageTableName = "DT_CapturedCagePal";
    /// <summary>The name of the character table of the humans.</summary>
    public const string HumanTableName = "DT_PalHumanParameter";
    /// <summary>The name of the character table of the pals.</summary>
    public const string MonsterTableName = "DT_PalMonsterParameter";

    /// <summary>
    /// The file names of the weapon icon PNG files, keyed by the weapon type in the character table's
    /// <c>Weapon</c> column.
    /// </summary>
    public static IReadOnlyDictionary<string, string> WeaponIcons { get; } = new Dictionary<string, string> {
        { "AssaultRifle", "T_itemicon_Weapon_AssaultRifle_Default1.png" },
        { "Handgun", "T_itemicon_Weapon_HandGun_Default.png" },
        { "Shotgun", "T_itemicon_Weapon_PumpActionShotgun.png" },
        { CharacterNames.RocketLauncherWeapon, "T_itemicon_Weapon_Launcher_Default.png" },
        { "MeleeWeapon", "T_itemicon_Weapon_Bat.png" },
        { "ThrowObject", "T_itemicon_Weapon_FragGrenade.png" },
        { CharacterNames.FlameThrowerWeapon, "T_itemicon_Weapon_FlameThrower_Default.png" },
        { CharacterNames.GatlingGunWeapon, "T_itemicon_Weapon_GatlingGun.png" },
        { "BowGun", "T_itemicon_Weapon_BowGun.png" },
        { "LaserRifle", "T_itemicon_Weapon_LaserRifle.png" },
        { CharacterNames.MissileLauncherWeapon, "T_itemicon_Weapon_GuidedMissileLauncher.png" },
        { CharacterNames.GrenadeLauncherWeapon, "T_itemicon_Weapon_GrenadeLauncher.png" },
        { "Katana", "T_itemicon_Weapon_Katana.png" },
        { "GiantClub", "T_itemicon_Weapon_Bat.png" },
    }.AsReadOnly();
}