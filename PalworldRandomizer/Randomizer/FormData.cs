namespace PalworldRandomizer.Randomizer;

/// <summary>
/// The settings of the main page form. The randomizer reads them, and templates save them to and load them from
/// JSON. Each property has the name of its control with the first letter in upper case, which the main page uses
/// to read and restore the form. A label in parentheses below is the text shown next to the control.
/// </summary>
public class FormData {
    /// <summary>
    /// Seed of the random number generator for a generation run (Random Seed). Before each run the Generate button
    /// writes a new seed to the box, unless <see cref="RandomSeedLocked"/> is set or <see cref="MethodNone"/> is
    /// selected.
    /// </summary>
    public int RandomSeed { get; set; }
    /// <summary>
    /// Keeps the Random Seed box unchanged when Generate is clicked (Lock Seed). Only the page's Generate handler reads
    /// the check box; the randomizer does not use this value.
    /// </summary>
    public bool RandomSeedLocked { get; set; }
    /// <summary>Randomizes the overworld spawn areas (Overworld Pals).</summary>
    public bool RandomizeField { get; set; }
    /// <summary>Randomizes the dungeon spawn areas (Dungeon Pals).</summary>
    public bool RandomizeDungeons { get; set; }
    /// <summary>Randomizes the dungeon boss spawn areas (Dungeon Bosses).</summary>
    public bool RandomizeDungeonBosses { get; set; }
    /// <summary>Randomizes the overworld boss spawn areas (Overworld Bosses).</summary>
    public bool RandomizeFieldBosses { get; set; }
    /// <summary>Value of the hidden Predators check box. The randomizer does not read it.</summary>
    public bool RandomizePredators { get; set; }
    /// <summary>
    /// Predator spawn rate in percent, from a hidden box. The randomizer clamps it to 0 to 100 but does not use the
    /// result.
    /// </summary>
    public int PredatorChance { get; set; }
    /// <summary>Randomizes the Pals in cages (Cages).</summary>
    public bool RandomizeCages { get; set; }
    /// <summary>Randomizes what overworld eggs hatch into (Overworld Eggs).</summary>
    public bool RandomizeEggs { get; set; }
    /// <summary>Value of the hidden Quest Areas check box. The randomizer does not read it.</summary>
    public bool RandomizeQuests { get; set; }
    /// <summary>Value of the hidden Mimics check box. The randomizer does not read it.</summary>
    public bool RandomizeMimics { get; set; }
    /// <summary>
    /// Randomizes the global spawn areas, the spawner files with "allarea" in their name (Global Spawns). For those
    /// areas this setting decides alone; their other area type settings are not checked.
    /// </summary>
    public bool RandomizeAllArea { get; set; }
    /// <summary>
    /// Randomizes the solo spawn areas, non-boss areas with a single spawn group or a single species (Solo Spawns),
    /// even when their area type is turned off. A solo area that is also a global spawn area still needs
    /// <see cref="RandomizeAllArea"/>.
    /// </summary>
    public bool RandomizeSingleSpawns { get; set; }
    /// <summary>
    /// Replaces the leader of each human boss area with a random human boss, and the other squad members with random
    /// human bosses or humans (Human Bosses). The HumanBoss counts set the squad sizes.
    /// </summary>
    public bool RandomizeHumanBosses { get; set; }
    /// <summary>
    /// Replaces the Pals that accompany the humans of human boss areas with random Pals and Pal bosses (Human Boss
    /// Pals). The HumanBossPal counts set how many.
    /// </summary>
    public bool RandomizeHumanBossesPals { get; set; }
    /// <summary>
    /// After every area is generated, pools the groups of the areas of each kind and deals them out again so each area
    /// gets a similar rarity mix (Equalize Global Rarity). Takes effect only with <see cref="MethodCustomSize"/> or
    /// <see cref="MethodLocalSwap"/>, and with <see cref="VanillaRestrict"/> off.
    /// </summary>
    public bool EqualizeAreaRarity { get; set; }
    /// <summary>
    /// Area group type in which every allowed species appears in every randomized area (All Species Everywhere).
    /// Overworld boss areas get one group unless <see cref="FieldBossExtended"/> is set.
    /// </summary>
    public bool MethodFull { get; set; }
    /// <summary>
    /// Area group type in which each randomized area gets <see cref="SpawnListSize"/> groups (Custom Groups Count).
    /// </summary>
    public bool MethodCustomSize { get; set; }
    /// <summary>Number of groups per area when <see cref="MethodCustomSize"/> is selected.</summary>
    public int SpawnListSize { get; set; }
    /// <summary>
    /// Area group type in which each randomized area gets as many groups as it has in vanilla (Match Vanilla Groups
    /// Count). The randomizer does not read this value: it is the case left when no other type is selected.
    /// </summary>
    public bool MethodLocalSwap { get; set; }
    /// <summary>
    /// Area group type in which every species that leads a vanilla group is mapped to one random replacement group,
    /// used everywhere that species led a group (Global Species Swap).
    /// </summary>
    public bool MethodGlobalSwap { get; set; }
    /// <summary>
    /// Area group type that keeps the vanilla groups (No Randomization). Species that the Spawn settings do not allow
    /// are removed, and the level, count, night-only and egg settings still apply.
    /// </summary>
    public bool MethodNone { get; set; }
    /// <summary>
    /// Adds the randomized groups to the vanilla groups of each area instead of replacing them (Add To Vanilla With
    /// Probability).
    /// </summary>
    public bool VanillaPlus { get; set; }
    /// <summary>
    /// Share in percent of an area's spawn weight that goes to the randomized groups when <see cref="VanillaPlus"/> is
    /// set, clamped to 1 to 99.
    /// </summary>
    public int VanillaPlusChance { get; set; }
    /// <summary>
    /// Puts the members of each area's vanilla groups at the front of its randomized groups, spreading the vanilla
    /// groups over the new ones by weight (Merge Vanilla). Cages and eggs are skipped.
    /// </summary>
    public bool VanillaMerge { get; set; }
    /// <summary>
    /// Applies the level, count, night-only and egg respawn settings to the vanilla groups that
    /// <see cref="VanillaPlus"/> adds (Filter Vanilla Before Adding).
    /// </summary>
    public bool VanillaPlusFilter { get; set; }
    /// <summary>
    /// Applies the level, count, night-only and egg respawn settings to the vanilla groups that
    /// <see cref="VanillaMerge"/> merges (Filter Vanilla Before Merging).
    /// </summary>
    public bool VanillaMergeFilter { get; set; }
    /// <summary>
    /// Spawn group type that draws whole vanilla groups, with their members and counts (Vanilla-Based).
    /// </summary>
    public bool GroupVanilla { get; set; }
    /// <summary>
    /// Spawn group type that builds new groups from random species, sized by the GroupMin and GroupMax settings
    /// (Randomized).
    /// </summary>
    public bool GroupRandom { get; set; }
    /// <summary>
    /// Lets an overworld boss area hold more than one group (Multiple Overworld Boss Spawns). When false, each gets
    /// one.
    /// </summary>
    public bool FieldBossExtended { get; set; }
    /// <summary>
    /// Smallest size of a group built by <see cref="GroupRandom"/> in a non-boss area (Randomized Group Size).
    /// </summary>
    public int GroupMin { get; set; }
    /// <summary>Largest size of a group built by <see cref="GroupRandom"/> in a non-boss area.</summary>
    public int GroupMax { get; set; }
    /// <summary>Smallest size of a group built by <see cref="GroupRandom"/> in a boss area (Bosses).</summary>
    public int GroupMinBoss { get; set; }
    /// <summary>Largest size of a group built by <see cref="GroupRandom"/> in a boss area.</summary>
    public int GroupMaxBoss { get; set; }
    /// <summary>
    /// Fills the randomized groups of boss areas with bosses only, instead of one boss with non-boss companions (Boss
    /// Groups Are All Bosses).
    /// </summary>
    public bool MultiBoss { get; set; }
    /// <summary>
    /// Limits each area to the species of its vanilla groups (Restrict To Vanilla), and keeps Bosses Everywhere out of
    /// non-egg areas whose vanilla groups are all humans. With <see cref="MethodGlobalSwap"/> only the second part
    /// applies.
    /// </summary>
    public bool VanillaRestrict { get; set; }
    /// <summary>Smallest number of humans in a human boss squad, clamped to 1 to 3 (Human Bosses: Total).</summary>
    public int HumanBossMin { get; set; }
    /// <summary>Largest number of humans in a human boss squad, clamped to 3.</summary>
    public int HumanBossMax { get; set; }
    /// <summary>Smallest number of human bosses in a squad, the leader included (Human Bosses: Bosses).</summary>
    public int HumanBossBossMin { get; set; }
    /// <summary>Largest number of human bosses in a squad, the leader included.</summary>
    public int HumanBossBossMax { get; set; }
    /// <summary>
    /// Smallest number of Pals added to a human boss area, one per human, clamped to 0 to 3 (Pal Total).
    /// </summary>
    public int HumanBossPalMin { get; set; }
    /// <summary>Largest number of Pals added to a human boss area, clamped to 3.</summary>
    public int HumanBossPalMax { get; set; }
    /// <summary>Smallest number of the added Pals that are Pal bosses (Pal Bosses).</summary>
    public int HumanBossPalBossMin { get; set; }
    /// <summary>Largest number of the added Pals that are Pal bosses.</summary>
    public int HumanBossPalBossMax { get; set; }
    /// <summary>
    /// Raises the minimum level of rare Pals to <see cref="Rarity67MinLevel"/> or <see cref="Rarity8UpMinLevel"/>
    /// (Minimum Level For Rare Pals). Cages and eggs are not affected.
    /// </summary>
    public bool RarityLevelBoost { get; set; }
    /// <summary>Minimum level of Pals with rarity 6 or 7 when <see cref="RarityLevelBoost"/> is set.</summary>
    public int Rarity67MinLevel { get; set; }
    /// <summary>Minimum level of Pals with rarity 8 or more when <see cref="RarityLevelBoost"/> is set.</summary>
    public int Rarity8UpMinLevel { get; set; }
    /// <summary>
    /// Removes the non-boss Pals with rarity 9 or more from the spawn pool, so they appear only as bosses (Rare (9+)
    /// Pals Are Boss-Only).
    /// </summary>
    public bool Rarity9UpBossOnly { get; set; }
    /// <summary>
    /// Keeps Pals with rarity 8 or more out of randomized groups with other species (Rare (8+) Pals Always Solo).
    /// </summary>
    public bool Rarity8UpSolo { get; set; }
    /// <summary>
    /// Allows at most one species with rarity 8 or more in a randomized group (Rare (8+) Pals Sanity). Ignored when
    /// <see cref="Rarity8UpSolo"/> is set.
    /// </summary>
    public bool Rarity8UpSanity { get; set; }
    /// <summary>Allows randomized groups that mix humans and Pals (Allow Mixed Pal/Human Groups).</summary>
    public bool MixHumanAndPal { get; set; }
    /// <summary>
    /// Keeps non-aggressive humans out of randomized groups with aggressive humans, warlike Pals or bosses (Non-Aggro
    /// Human Sanity).
    /// </summary>
    public bool SeparateAggroHumans { get; set; }
    /// <summary>
    /// Adds boss groups to the randomized overworld areas that are not boss areas (Bosses Everywhere).
    /// </summary>
    public bool BossesEverywhere { get; set; }
    /// <summary>
    /// Share in percent of an area's spawn weight that goes to the boss groups of <see cref="BossesEverywhere"/>,
    /// clamped to 1 to 100. At 100 the area holds only the boss groups.
    /// </summary>
    public int BossesEverywhereChance { get; set; }
    /// <summary>
    /// Adds boss groups to the randomized dungeon areas that are not boss areas (Bosses Everywhere (Dungeons)).
    /// </summary>
    public bool BossesEverywhereDungeons { get; set; }
    /// <summary>
    /// Share in percent of a dungeon area's spawn weight that goes to the boss groups of
    /// <see cref="BossesEverywhereDungeons"/>, clamped to 1 to 100.
    /// </summary>
    public int BossesEverywhereDungeonsChance { get; set; }
    /// <summary>Lets randomized overworld eggs hatch boss Pals (Boss Eggs).</summary>
    public bool BossEggs { get; set; }
    /// <summary>
    /// Share in percent of an egg's spawn weight that goes to boss Pals when <see cref="BossEggs"/> is set, clamped to
    /// 1 to 100.
    /// </summary>
    public int BossEggsChance { get; set; }
    /// <summary>
    /// Keeps flying Pals in randomized groups of their own (Flying Pal Sanity): a group led by a flying Pal gets only
    /// flying members, and other groups get none.
    /// </summary>
    public bool SeparateFlying { get; set; }
    /// <summary>Value of the hidden Restrict Predators check box. The randomizer does not read it.</summary>
    public bool PredatorConstraint { get; set; }
    /// <summary>Allows humans in cages (Allow Caged Humans).</summary>
    public bool AllowCagedHumans { get; set; }
    /// <summary>
    /// Leaves the spawner BP_PalSpawner_Sheets_green_A_SheepBall.uasset unrandomized (Lamball At Start).
    /// </summary>
    public bool StartSheepBall { get; set; }
    /// <summary>
    /// Value of the hidden Min 1 Count Solo Pals check box: raises the minimum count of the only member of a
    /// one-species group to at least 1.
    /// </summary>
    public bool MinOneCountSolo { get; set; }
    /// <summary>
    /// Highest damage multiplier of non-boss humans (Damage Multiplier Cap: Humans). The saved PalSchema mod lowers the
    /// EnemyInflictDamageRate of each spawned character above its cap to the cap.
    /// </summary>
    public decimal HumanDamageCap { get; set; }
    /// <summary>Highest damage multiplier of human bosses (Human Bosses).</summary>
    public decimal HumanBossDamageCap { get; set; }
    /// <summary>Highest damage multiplier of Pals whose name starts with "PREDATOR_" (Predators).</summary>
    public decimal PredatorDamageCap { get; set; }
    /// <summary>Highest damage multiplier of Pals whose name starts with "RAID_" (Raid Bosses).</summary>
    public decimal RaidDamageCap { get; set; }
    /// <summary>
    /// Probability type that gives each group a random weight from <see cref="WeightUniformMin"/> to
    /// <see cref="WeightUniformMax"/> (Random Weight Range).
    /// </summary>
    public bool WeightTypeUniform { get; set; }
    /// <summary>
    /// Probability type that computes each group's weight from the rarity of its members with
    /// <see cref="WeightCustom"/> (Rarity-Based Weights).
    /// </summary>
    public bool WeightTypeCustom { get; set; }
    /// <summary>Lowest random group weight for <see cref="WeightTypeUniform"/>.</summary>
    public int WeightUniformMin { get; set; }
    /// <summary>Highest random group weight for <see cref="WeightTypeUniform"/>.</summary>
    public int WeightUniformMax { get; set; }
    /// <summary>
    /// Weight per rarity for <see cref="WeightTypeCustom"/>. Indexes 1 to 10 and 20 hold the boxes of the same
    /// number; the other indexes stay 0. Rarities 11 to 19 use the weight of 10 or 20, or a blend of both, by
    /// <see cref="WeightCustomMode"/>. A 0 removes the Pals of that rarity from the spawn pool.
    /// </summary>
    public int[] WeightCustom { get; set; } = new int[21];
    /// <summary>
    /// How a group's weight is computed from its members, one of the <see cref="GroupWeightMode"/> names (Group Weight
    /// Mode).
    /// </summary>
    public string WeightCustomMode { get; set; } = string.Empty;
    /// <summary>Rarity the randomizer gives non-boss humans (Human Rarity).</summary>
    public int HumanRarity { get; set; }
    /// <summary>Rarity the randomizer gives human bosses (Human Boss).</summary>
    public int HumanBossRarity { get; set; }
    /// <summary>Highest rarity allowed in cages (Max Cage Rarity).</summary>
    public int MaxCageRarity { get; set; }
    /// <summary>
    /// Gives the groups of each area with more than one group fixed shares of a total by weight band, day and
    /// night-only groups separately (Convert Weights To Percentages): groups with weights below 5, 10, 16 and 31 and
    /// the rest get about 1, 5, 10, 25 and 59 percent. Used only with <see cref="WeightTypeCustom"/>.
    /// </summary>
    public bool WeightAdjustProbability { get; set; }
    /// <summary>
    /// Computes the rarity-based weight of a group with bosses from its bosses only (Prioritize Boss Rarity).
    /// </summary>
    public bool WeightPrioritizeBoss { get; set; }
    /// <summary>Weight multiplier in percent for humans whose AI response is not "Kill_All" (Human Weight).</summary>
    public int HumanWeight { get; set; }
    /// <summary>Weight multiplier in percent for humans whose AI response is "Kill_All" (Aggro Human Weight).</summary>
    public int HumanWeightAggro { get; set; }
    /// <summary>Weight multiplier for night-only groups (Night-Only Weight Multiplier).</summary>
    public decimal WeightNightOnly { get; set; }
    /// <summary>
    /// How an area's weights are scaled down when their sum overflows, one of the
    /// <see cref="Randomizer.OverflowFixMode"/> names (Int Overflow Fix).
    /// </summary>
    public string OverflowFixMode { get; set; } = string.Empty;
    /// <summary>Allows normal Pals in the spawn pool (Pals).</summary>
    public bool SpawnPals { get; set; }
    /// <summary>Allows aggressive humans in the spawn pool (Humans (Aggressive)).</summary>
    public bool SpawnHumans { get; set; }
    /// <summary>Allows police in the spawn pool (Police).</summary>
    public bool SpawnPolice { get; set; }
    /// <summary>Allows guards in the spawn pool (Guards).</summary>
    public bool SpawnGuards { get; set; }
    /// <summary>Allows item merchants in the spawn pool (Item Merchants).</summary>
    public bool SpawnTraders { get; set; }
    /// <summary>Allows Pal merchants in the spawn pool (Pal Merchants).</summary>
    public bool SpawnPalTraders { get; set; }
    /// <summary>Allows tower bosses and their non-boss companions in the spawn pool (Tower Bosses).</summary>
    public bool SpawnTowerBosses { get; set; }
    /// <summary>Allows the boss versions of normal Pals in the spawn pool (Normal Bosses).</summary>
    public bool SpawnAlphas { get; set; }
    /// <summary>Allows raid bosses in the spawn pool (Raid Bosses).</summary>
    public bool SpawnRaidBosses { get; set; }
    /// <summary>Allows predators in the spawn pool (Predators).</summary>
    public bool SpawnPredators { get; set; }
    /// <summary>Allows human bosses in the spawn pool (Human Bosses).</summary>
    public bool SpawnHumanBosses { get; set; }
    /// <summary>Allows Dr. Brawn in the spawn pool (Dr. Brawn).</summary>
    public bool SpawnSpecial { get; set; }
    /// <summary>Allows Terraria monsters in the spawn pool (Terraria Monsters).</summary>
    public bool SpawnTerraria { get; set; }
    /// <summary>Allows Terraria bosses in the spawn pool (Terraria Bosses).</summary>
    public bool SpawnTerrariaBosses { get; set; }
    /// <summary>Allows tower humans in the spawn pool (Tower Humans).</summary>
    public bool SpawnTowerHumans { get; set; }
    /// <summary>Allows police Pals in the spawn pool (Police Pals).</summary>
    public bool SpawnPolicePals { get; set; }
    /// <summary>Allows the extra humans in the spawn pool (Extra Humans).</summary>
    public bool SpawnUselessHumans { get; set; }
    /// <summary>Allows villagers in the spawn pool (Villagers).</summary>
    public bool SpawnVillagers { get; set; }
    /// <summary>
    /// Level multiplier in percent for non-boss spawns in overworld areas (Level Adjustment: Overworld).
    /// </summary>
    public int FieldLevel { get; set; }
    /// <summary>Level multiplier in percent for non-boss spawns in dungeon areas (Dungeon).</summary>
    public int DungeonLevel { get; set; }
    /// <summary>Level multiplier in percent for bosses in overworld areas (Overworld Boss).</summary>
    public int FieldBossLevel { get; set; }
    /// <summary>Level multiplier in percent for bosses in dungeon areas (Dungeon Boss).</summary>
    public int DungeonBossLevel { get; set; }
    /// <summary>Level multiplier in percent for predators in any area (Predator).</summary>
    public int PredatorLevel { get; set; }
    /// <summary>Level multiplier in percent for caged spawns (Cage). Eggs keep their levels.</summary>
    public int CageLevel { get; set; }
    /// <summary>Applies <see cref="LevelCap"/> (Level Cap). When false, the cap is 80.</summary>
    public bool EnableLevelCap { get; set; }
    /// <summary>Highest level any spawn can get when <see cref="EnableLevelCap"/> is set.</summary>
    public int LevelCap { get; set; }
    /// <summary>
    /// Level of the non-boss companions in a boss group, in percent of the boss's level (w/Boss Level Scale).
    /// </summary>
    public int BossAddLevel { get; set; }
    /// <summary>
    /// Applies <see cref="BossAddLevel"/> to the companions in vanilla boss groups too (Enforce Vanilla w/Boss Levels).
    /// </summary>
    public bool ForceAddLevel { get; set; }
    /// <summary>
    /// How the level multipliers change a level range, one of the <see cref="Randomizer.LevelScaleMode"/> names (Scale
    /// Mode).
    /// </summary>
    public string LevelScaleMode { get; set; } = string.Empty;
    /// <summary>
    /// Lowest level when <see cref="LevelScaleMode"/> is <see cref="Randomizer.LevelScaleMode.Random"/> (Level Range).
    /// </summary>
    public int RandomLevelMin { get; set; }
    /// <summary>
    /// Highest level when <see cref="LevelScaleMode"/> is <see cref="Randomizer.LevelScaleMode.Random"/>.
    /// </summary>
    public int RandomLevelMax { get; set; }
    /// <summary>
    /// Lowest count of each member of a new group before the count multiplier (Base Count). Not used with
    /// <see cref="GroupVanilla"/>, which keeps the vanilla counts.
    /// </summary>
    public int BaseCountMin { get; set; }
    /// <summary>Highest count of each member of a new group before the count multiplier.</summary>
    public int BaseCountMax { get; set; }
    /// <summary>
    /// Count multiplier in percent for non-boss spawns in overworld areas (Individual Count Multiplier: Overworld).
    /// Cages and eggs keep a count of 1.
    /// </summary>
    public int FieldCount { get; set; }
    /// <summary>Count multiplier in percent for non-boss spawns in dungeon areas (Dungeon).</summary>
    public int DungeonCount { get; set; }
    /// <summary>Count multiplier in percent for bosses in overworld areas (Overworld Boss).</summary>
    public int FieldBossCount { get; set; }
    /// <summary>Count multiplier in percent for bosses in dungeon areas (Dungeon Boss).</summary>
    public int DungeonBossCount { get; set; }
    /// <summary>Count multiplier in percent for predators in any area (Predator).</summary>
    public int PredatorCount { get; set; }
    /// <summary>
    /// Lowest count of a non-boss member after the multiplier, for every member but the first (Count Min/Max).
    /// </summary>
    public int CountClampMin { get; set; }
    /// <summary>Highest count of a non-boss member after the multiplier, for every member but the first.</summary>
    public int CountClampMax { get; set; }
    /// <summary>Lowest count of the first member of a group when it is not a boss (First Pal Min/Max).</summary>
    public int CountClampFirstMin { get; set; }
    /// <summary>Highest count of the first member of a group when it is not a boss.</summary>
    public int CountClampFirstMax { get; set; }
    /// <summary>Lowest count of a boss member, for every member but the first (Boss Min/Max).</summary>
    public int CountClampBossMin { get; set; }
    /// <summary>Highest count of a boss member, for every member but the first.</summary>
    public int CountClampBossMax { get; set; }
    /// <summary>Lowest count of the first member of a group when it is a boss (First Boss Min/Max).</summary>
    public int CountClampFirstBossMin { get; set; }
    /// <summary>Highest count of the first member of a group when it is a boss.</summary>
    public int CountClampFirstBossMax { get; set; }
    /// <summary>
    /// Makes groups led by nocturnal Pals night-only in overworld areas (Nocturnal Pals Are Night-Only (Overworld)).
    /// </summary>
    public bool NightOnly { get; set; }
    /// <summary>Makes groups led by nocturnal Pals night-only in dungeon areas.</summary>
    public bool NightOnlyDungeons { get; set; }
    /// <summary>Makes groups led by nocturnal Pals night-only in dungeon boss areas.</summary>
    public bool NightOnlyDungeonBosses { get; set; }
    /// <summary>Makes groups led by nocturnal Pals night-only in overworld boss areas.</summary>
    public bool NightOnlyBosses { get; set; }
    /// <summary>
    /// Value of the hidden Nocturnal Pals Are Night-Only (Predators) check box. The randomizer does not read it.
    /// </summary>
    public bool NightOnlyPredators { get; set; }
    /// <summary>Hours part of the egg respawn time (Egg Respawn Time). See <see cref="EggRespawnTime"/>.</summary>
    public int EggRespawnHours { get; set; }
    /// <summary>Minutes part of the egg respawn time. See <see cref="EggRespawnTime"/>.</summary>
    public int EggRespawnMinutes { get; set; }
    /// <summary>Seconds part of the egg respawn time. See <see cref="EggRespawnTime"/>.</summary>
    public int EggRespawnSeconds { get; set; }

    /// <summary>The egg respawn time in minutes.</summary>
    public float EggRespawnTime() =>
        Math.Max(0, EggRespawnHours) * 60 + Math.Max(0, EggRespawnMinutes) + Math.Max(0, EggRespawnSeconds) / 60.0f;
}