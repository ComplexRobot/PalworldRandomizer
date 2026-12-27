namespace PalworldRandomizer.Core.PalworldDefinitions;

/// <summary>
/// Prefixes, suffixes and words of the game's character names and spawner file names that the engine sorts them by.
/// </summary>
public static class NameAffixes {
    /// <summary>The prefix of the name of a boss.</summary>
    public const string BossPrefix = "BOSS_";
    /// <summary>The prefix of the name of a tower boss.</summary>
    public const string TowerBossPrefix = "GYM_";
    /// <summary>The prefix of the name of a raid boss.</summary>
    public const string RaidBossPrefix = "RAID_";
    /// <summary>The prefix of the name of a predator.</summary>
    public const string PredatorPrefix = "PREDATOR_";
    /// <summary>The prefix of the name of a summoned pal.</summary>
    public const string SummonPrefix = "SUMMON_";
    /// <summary>The prefix of the name of a quest character.</summary>
    public const string QuestPrefix = "Quest_";
    /// <summary>The prefix of the name of a PIDF Rider pal.</summary>
    public const string PolicePrefix = "POLICE_";
    /// <summary>The prefix that a character name follows in the key of its name text.</summary>
    public const string PalNameTextPrefix = "PAL_NAME_";

    /// <summary>The suffix of the name of an oil rig pal.</summary>
    public const string OilrigSuffix = "_Oilrig";
    /// <summary>The suffix of the name of a quest pal.</summary>
    public const string QuestSuffix = "_Quest";
    /// <summary>The suffix of the name of a friendly quest pal.</summary>
    public const string QuestFriendSuffix = "_Quest_Friend";
    /// <summary>The suffix of the name of a hostile quest pal.</summary>
    public const string QuestEnemySuffix = "_Quest_Enemy";
    /// <summary>The suffix of the name of a tower pal.</summary>
    public const string TowerSuffix = "_Tower";
    /// <summary>The suffix of the name of a non-boss variant from a tower boss fight.</summary>
    public const string OtomoSuffix = "_Otomo";
    /// <summary>The suffix of the name of a flower variant.</summary>
    public const string FlowerSuffix = "_Flower";
    /// <summary>The suffix of the name of the second variant of a boss.</summary>
    public const string SecondVariantSuffix = "_2";
    /// <summary>The suffix of the name of the avatar of the second variant of a tower boss.</summary>
    public const string SecondVariantAvatarSuffix = "_2_Avatar";
    /// <summary>The suffix of the name of the servant of the second variant of a tower boss.</summary>
    public const string SecondVariantServantSuffix = "_2_Servant";
    /// <summary>The suffix of the name of a human from the tower boss fights.</summary>
    public const string TowerHumanSuffix = "Boss";
    /// <summary>The suffix of the name of an invader.</summary>
    public const string InvaderSuffix = "_Invader";

    /// <summary>The prefix of the file name of a pal spawner.</summary>
    public const string PalSpawnerPrefix = "BP_PalSpawner_";
    /// <summary>The prefix of the file name of a pal spawner sheet, which the simple name of its area omits.</summary>
    public const string PalSpawnerSheetsPrefix = "BP_PalSpawner_Sheets_";
    /// <summary>The prefix of the file name of a spawner of one human boss.</summary>
    public const string MonoHumanBossSpawnerPrefix = "BP_MonoNPCSpawnerBossBase_";
    /// <summary>The prefix of the file name of a spawner of a squad of human bosses.</summary>
    public const string SquadHumanBossSpawnerPrefix = "BP_SquadNPCSpawnerBossBase_";
    /// <summary>The prefix of the file name of an egg spawner.</summary>
    public const string EggSpawnerPrefix = "bp_palmapobjectspawner_";
    /// <summary>The word that the file name of a spawner in a dungeon contains.</summary>
    public const string DungeonSpawnerWord = "dungeon";
    /// <summary>The word that the file name of a spawner with spawn points all over the map contains.</summary>
    public const string AllAreaSpawnerWord = "allarea";
}