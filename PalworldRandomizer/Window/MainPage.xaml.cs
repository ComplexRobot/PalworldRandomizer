using System.Diagnostics;
using System.IO;
using System.Numerics;
using System.Reflection;
using System.Runtime.ExceptionServices;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using Microsoft.Win32;
using Newtonsoft.Json;
using PalworldRandomizer.Randomizer;
using PalworldRandomizer.Serializer;

namespace PalworldRandomizer.Window;

/// <summary>
/// Names of the ways a group's rarity-based weight is computed from its members. Each value is an item of the Group
/// Weight Mode combo box and can be stored in <see cref="FormData.WeightCustomMode"/>.
/// </summary>
public static class GroupWeightMode {
    /// <summary>The group weight is the sum of the members' rarity weights.</summary>
    public static readonly string WeightSum = "Weight Sum";
    /// <summary>The group weight is the average of the members' rarity weights.</summary>
    public static readonly string WeightAverage = "Weight Average";
    /// <summary>The members' rarities are averaged and the weight of the rounded average is used.</summary>
    public static readonly string RarityAverageRounded = "Rarity Average (Rounded)";
    /// <summary>
    /// The members' rarities are averaged and the weight is blended between the weights of the two rarities around the
    /// average, by its fraction.
    /// </summary>
    public static readonly string RarityAverageBlend = "Rarity Average (Blend Fractions)";
    /// <summary>
    /// As <see cref="RarityAverageRounded"/> below an average rarity of 10; from 10 up, the weight is blended between
    /// the weights of rarity 10 and 20.
    /// </summary>
    public static readonly string RarityAverageBlend10To20 = "Rarity Average (Blend 10 to 20)";
    /// <summary>The group weight is the weight of the member with the lowest rarity.</summary>
    public static readonly string RarityMinimum = "Rarity Minimum";
    /// <summary>The group weight is the weight of the member with the highest rarity.</summary>
    public static readonly string RarityMaximum = "Rarity Maximum";
    /// <summary>The group weight is the smallest of the members' rarity weights. The form's default.</summary>
    public static readonly string WeightMinimum = "Weight Minimum";
    /// <summary>The group weight is the largest of the members' rarity weights.</summary>
    public static readonly string WeightMaximum = "Weight Maximum";
}

/// <summary>
/// Names of the ways an area's spawn weights are scaled down when their sum is larger than <see cref="int.MaxValue"/>.
/// Each value is an item of the Int Overflow Fix combo box and can be stored in <see cref="FormData.OverflowFixMode"/>.
/// Areas whose type's night-only setting is off, and areas that had their vanilla groups added (Add To Vanilla),
/// always scale all entries.
/// </summary>
public static class OverflowFixMode {
    /// <summary>Scales every entry of the area by the same factor.</summary>
    public static readonly string ScaleAll = "Scale All";
    /// <summary>
    /// Scales only the night-only entries when the day entries leave room for them, otherwise every entry.
    /// </summary>
    public static readonly string ScaleNightOnly = "Scale Night-Only";
    /// <summary>
    /// Divides the day entries by their smallest weight first, then scales every entry if the sum is still too large.
    /// The form's default.
    /// </summary>
    public static readonly string Dynamic = "Dynamic (Multi-Pass)";
}

/// <summary>
/// Names of the ways a level multiplier changes a spawn's level range. Each value is an item of the Scale Mode combo
/// box and can be stored in <see cref="FormData.LevelScaleMode"/>.
/// </summary>
public static class LevelScaleMode {
    /// <summary>Multiplies the average level and keeps the width of the range.</summary>
    public static readonly string Average = "Average Level";
    /// <summary>Multiplies the minimum and the maximum level. The form's default.</summary>
    public static readonly string BothLevels = "Full";
    /// <summary>Multiplies only the maximum level.</summary>
    public static readonly string MaxLevel = "Max. Level";
    /// <summary>
    /// Keeps the minimum level when the multiplied average is higher, or the maximum when it is lower, and moves the
    /// other end so the range centers on the multiplied average.
    /// </summary>
    public static readonly string LockExtreme = "Extend Min./Max.";
    /// <summary>
    /// Starts the range at level 1 when the multiplied average is in the lower half of the levels, or ends it at the
    /// level cap otherwise, and moves the other end so the range centers on the multiplied average.
    /// </summary>
    public static readonly string MaxRange = "Maximize Range";
    /// <summary>Multiplies only the minimum level.</summary>
    public static readonly string MinLevel = "Min. Level";
    /// <summary>
    /// Ignores the original levels and uses <see cref="FormData.RandomLevelMin"/> to
    /// <see cref="FormData.RandomLevelMax"/>.
    /// </summary>
    public static readonly string Random = "Random";
}

/// <summary>
/// The settings of the main page form. A new instance copies the value of every form control; the randomizer
/// reads the instance, and templates save it to and load it from JSON.
/// Each property has the name of its control with the first letter in upper case, which
/// <see cref="RestoreToWindow"/> relies on. A label in parentheses below is the text shown next to the control.
/// </summary>
/// <param name="window">The page whose controls give the initial values.</param>
public class FormData(MainPage window) {
    /// <summary>
    /// Copies the form values of <see cref="MainPage.Instance"/>. Json.NET uses this constructor when it loads a
    /// template, so a setting missing from the file keeps its current form value.
    /// </summary>
    public FormData() : this(MainPage.Instance) { }

    /// <summary>
    /// Seed of the random number generator for a generation run (Random Seed). Before each run the Generate button
    /// writes a new seed to the box, unless <see cref="RandomSeedLocked"/> is set or <see cref="MethodNone"/> is
    /// selected.
    /// </summary>
    public int RandomSeed { get; set; } = int.Parse(window.randomSeed.Text);
    /// <summary>
    /// Keeps the Random Seed box unchanged when Generate is clicked (Lock Seed). Only the page's Generate handler reads
    /// the check box; the randomizer does not use this value.
    /// </summary>
    public bool RandomSeedLocked { get; set; } = window.randomSeedLocked.IsChecked == true;
    /// <summary>Randomizes the overworld spawn areas (Overworld Pals).</summary>
    public bool RandomizeField { get; set; } = window.randomizeField.IsChecked == true;
    /// <summary>Randomizes the dungeon spawn areas (Dungeon Pals).</summary>
    public bool RandomizeDungeons { get; set; } = window.randomizeDungeons.IsChecked == true;
    /// <summary>Randomizes the dungeon boss spawn areas (Dungeon Bosses).</summary>
    public bool RandomizeDungeonBosses { get; set; } = window.randomizeDungeonBosses.IsChecked == true;
    /// <summary>Randomizes the overworld boss spawn areas (Overworld Bosses).</summary>
    public bool RandomizeFieldBosses { get; set; } = window.randomizeFieldBosses.IsChecked == true;
    /// <summary>Value of the hidden Predators check box. The randomizer does not read it.</summary>
    public bool RandomizePredators { get; set; } = window.randomizePredators.IsChecked == true;
    /// <summary>
    /// Predator spawn rate in percent, from a hidden box. The randomizer clamps it to 0 to 100 but does not use the
    /// result.
    /// </summary>
    public int PredatorChance { get; set; } = int.Parse(window.predatorChance.Text);
    /// <summary>Randomizes the Pals in cages (Cages).</summary>
    public bool RandomizeCages { get; set; } = window.randomizeCages.IsChecked == true;
    /// <summary>Randomizes what overworld eggs hatch into (Overworld Eggs).</summary>
    public bool RandomizeEggs { get; set; } = window.randomizeEggs.IsChecked == true;
    /// <summary>Value of the hidden Quest Areas check box. The randomizer does not read it.</summary>
    public bool RandomizeQuests { get; set; } = window.randomizeQuests.IsChecked == true;
    /// <summary>Value of the hidden Mimics check box. The randomizer does not read it.</summary>
    public bool RandomizeMimics { get; set; } = window.randomizeMimics.IsChecked == true;
    /// <summary>
    /// Randomizes the global spawn areas, the spawner files with "allarea" in their name (Global Spawns). For those
    /// areas this setting decides alone; their other area type settings are not checked.
    /// </summary>
    public bool RandomizeAllArea { get; set; } = window.randomizeAllArea.IsChecked == true;
    /// <summary>
    /// Randomizes the solo spawn areas, non-boss areas with a single spawn group or a single species (Solo Spawns),
    /// even when their area type is turned off. A solo area that is also a global spawn area still needs
    /// <see cref="RandomizeAllArea"/>.
    /// </summary>
    public bool RandomizeSingleSpawns { get; set; } = window.randomizeSingleSpawns.IsChecked == true;
    /// <summary>
    /// Replaces the leader of each human boss area with a random human boss, and the other squad members with random
    /// human bosses or humans (Human Bosses). The HumanBoss counts set the squad sizes.
    /// </summary>
    public bool RandomizeHumanBosses { get; set; } = window.randomizeHumanBosses.IsChecked == true;
    /// <summary>
    /// Replaces the Pals that accompany the humans of human boss areas with random Pals and Pal bosses (Human Boss
    /// Pals). The HumanBossPal counts set how many.
    /// </summary>
    public bool RandomizeHumanBossesPals { get; set; } = window.randomizeHumanBossesPals.IsChecked == true;
    /// <summary>
    /// After every area is generated, pools the groups of the areas of each kind and deals them out again so each area
    /// gets a similar rarity mix (Equalize Global Rarity). Takes effect only with <see cref="MethodCustomSize"/> or
    /// <see cref="MethodLocalSwap"/>, and with <see cref="VanillaRestrict"/> off.
    /// </summary>
    public bool EqualizeAreaRarity { get; set; } = window.equalizeAreaRarity.IsChecked == true;
    /// <summary>
    /// Area group type in which every allowed species appears in every randomized area (All Species Everywhere).
    /// Overworld boss areas get one group unless <see cref="FieldBossExtended"/> is set.
    /// </summary>
    public bool MethodFull { get; set; } = window.methodFull.IsChecked == true;
    /// <summary>
    /// Area group type in which each randomized area gets <see cref="SpawnListSize"/> groups (Custom Groups Count).
    /// </summary>
    public bool MethodCustomSize { get; set; } = window.methodCustomSize.IsChecked == true;
    /// <summary>Number of groups per area when <see cref="MethodCustomSize"/> is selected.</summary>
    public int SpawnListSize { get; set; } = int.Parse(window.spawnListSize.Text);
    /// <summary>
    /// Area group type in which each randomized area gets as many groups as it has in vanilla (Match Vanilla Groups
    /// Count). The randomizer does not read this value: it is the case left when no other type is selected.
    /// </summary>
    public bool MethodLocalSwap { get; set; } = window.methodLocalSwap.IsChecked == true;
    /// <summary>
    /// Area group type in which every species that leads a vanilla group is mapped to one random replacement group,
    /// used everywhere that species led a group (Global Species Swap).
    /// </summary>
    public bool MethodGlobalSwap { get; set; } = window.methodGlobalSwap.IsChecked == true;
    /// <summary>
    /// Area group type that keeps the vanilla groups (No Randomization). Species that the Spawn settings do not allow
    /// are removed, and the level, count, night-only and egg settings still apply.
    /// </summary>
    public bool MethodNone { get; set; } = window.methodNone.IsChecked == true;
    /// <summary>
    /// Adds the randomized groups to the vanilla groups of each area instead of replacing them (Add To Vanilla With
    /// Probability).
    /// </summary>
    public bool VanillaPlus { get; set; } = window.vanillaPlus.IsChecked == true;
    /// <summary>
    /// Share in percent of an area's spawn weight that goes to the randomized groups when <see cref="VanillaPlus"/> is
    /// set, clamped to 1 to 99.
    /// </summary>
    public int VanillaPlusChance { get; set; } = int.Parse(window.vanillaPlusChance.Text);
    /// <summary>
    /// Puts the members of each area's vanilla groups at the front of its randomized groups, spreading the vanilla
    /// groups over the new ones by weight (Merge Vanilla). Cages and eggs are skipped.
    /// </summary>
    public bool VanillaMerge { get; set; } = window.vanillaMerge.IsChecked == true;
    /// <summary>
    /// Applies the level, count, night-only and egg respawn settings to the vanilla groups that
    /// <see cref="VanillaPlus"/> adds (Filter Vanilla Before Adding).
    /// </summary>
    public bool VanillaPlusFilter { get; set; } = window.vanillaPlusFilter.IsChecked == true;
    /// <summary>
    /// Applies the level, count, night-only and egg respawn settings to the vanilla groups that
    /// <see cref="VanillaMerge"/> merges (Filter Vanilla Before Merging).
    /// </summary>
    public bool VanillaMergeFilter { get; set; } = window.vanillaMergeFilter.IsChecked == true;
    /// <summary>
    /// Spawn group type that draws whole vanilla groups, with their members and counts (Vanilla-Based).
    /// </summary>
    public bool GroupVanilla { get; set; } = window.groupVanilla.IsChecked == true;
    /// <summary>
    /// Spawn group type that builds new groups from random species, sized by the GroupMin and GroupMax settings
    /// (Randomized).
    /// </summary>
    public bool GroupRandom { get; set; } = window.groupRandom.IsChecked == true;
    /// <summary>
    /// Lets an overworld boss area hold more than one group (Multiple Overworld Boss Spawns). When false, each gets
    /// one.
    /// </summary>
    public bool FieldBossExtended { get; set; } = window.fieldBossExtended.IsChecked == true;
    /// <summary>
    /// Smallest size of a group built by <see cref="GroupRandom"/> in a non-boss area (Randomized Group Size).
    /// </summary>
    public int GroupMin { get; set; } = int.Parse(window.groupMin.Text);
    /// <summary>Largest size of a group built by <see cref="GroupRandom"/> in a non-boss area.</summary>
    public int GroupMax { get; set; } = int.Parse(window.groupMax.Text);
    /// <summary>Smallest size of a group built by <see cref="GroupRandom"/> in a boss area (Bosses).</summary>
    public int GroupMinBoss { get; set; } = int.Parse(window.groupMinBoss.Text);
    /// <summary>Largest size of a group built by <see cref="GroupRandom"/> in a boss area.</summary>
    public int GroupMaxBoss { get; set; } = int.Parse(window.groupMaxBoss.Text);
    /// <summary>
    /// Fills the randomized groups of boss areas with bosses only, instead of one boss with non-boss companions (Boss
    /// Groups Are All Bosses).
    /// </summary>
    public bool MultiBoss { get; set; } = window.multiBoss.IsChecked == true;
    /// <summary>
    /// Limits each area to the species of its vanilla groups (Restrict To Vanilla), and keeps Bosses Everywhere out of
    /// non-egg areas whose vanilla groups are all humans. With <see cref="MethodGlobalSwap"/> only the second part
    /// applies.
    /// </summary>
    public bool VanillaRestrict { get; set; } = window.vanillaRestrict.IsChecked == true;
    /// <summary>Smallest number of humans in a human boss squad, clamped to 1 to 3 (Human Bosses: Total).</summary>
    public int HumanBossMin { get; set; } = int.Parse(window.humanBossMin.Text);
    /// <summary>Largest number of humans in a human boss squad, clamped to 3.</summary>
    public int HumanBossMax { get; set; } = int.Parse(window.humanBossMax.Text);
    /// <summary>Smallest number of human bosses in a squad, the leader included (Human Bosses: Bosses).</summary>
    public int HumanBossBossMin { get; set; } = int.Parse(window.humanBossBossMin.Text);
    /// <summary>Largest number of human bosses in a squad, the leader included.</summary>
    public int HumanBossBossMax { get; set; } = int.Parse(window.humanBossBossMax.Text);
    /// <summary>
    /// Smallest number of Pals added to a human boss area, one per human, clamped to 0 to 3 (Pal Total).
    /// </summary>
    public int HumanBossPalMin { get; set; } = int.Parse(window.humanBossPalMin.Text);
    /// <summary>Largest number of Pals added to a human boss area, clamped to 3.</summary>
    public int HumanBossPalMax { get; set; } = int.Parse(window.humanBossPalMax.Text);
    /// <summary>Smallest number of the added Pals that are Pal bosses (Pal Bosses).</summary>
    public int HumanBossPalBossMin { get; set; } = int.Parse(window.humanBossPalBossMin.Text);
    /// <summary>Largest number of the added Pals that are Pal bosses.</summary>
    public int HumanBossPalBossMax { get; set; } = int.Parse(window.humanBossPalBossMax.Text);
    /// <summary>
    /// Raises the minimum level of rare Pals to <see cref="Rarity67MinLevel"/> or <see cref="Rarity8UpMinLevel"/>
    /// (Minimum Level For Rare Pals). Cages and eggs are not affected.
    /// </summary>
    public bool RarityLevelBoost { get; set; } = window.rarityLevelBoost.IsChecked == true;
    /// <summary>Minimum level of Pals with rarity 6 or 7 when <see cref="RarityLevelBoost"/> is set.</summary>
    public int Rarity67MinLevel { get; set; } = int.Parse(window.rarity67MinLevel.Text);
    /// <summary>Minimum level of Pals with rarity 8 or more when <see cref="RarityLevelBoost"/> is set.</summary>
    public int Rarity8UpMinLevel { get; set; } = int.Parse(window.rarity8UpMinLevel.Text);
    /// <summary>
    /// Removes the non-boss Pals with rarity 9 or more from the spawn pool, so they appear only as bosses (Rare (9+)
    /// Pals Are Boss-Only).
    /// </summary>
    public bool Rarity9UpBossOnly { get; set; } = window.rarity9UpBossOnly.IsChecked == true;
    /// <summary>
    /// Keeps Pals with rarity 8 or more out of randomized groups with other species (Rare (8+) Pals Always Solo).
    /// </summary>
    public bool Rarity8UpSolo { get; set; } = window.rarity8UpSolo.IsChecked == true;
    /// <summary>
    /// Allows at most one species with rarity 8 or more in a randomized group (Rare (8+) Pals Sanity). Ignored when
    /// <see cref="Rarity8UpSolo"/> is set.
    /// </summary>
    public bool Rarity8UpSanity { get; set; } = window.rarity8UpSanity.IsChecked == true;
    /// <summary>Allows randomized groups that mix humans and Pals (Allow Mixed Pal/Human Groups).</summary>
    public bool MixHumanAndPal { get; set; } = window.mixHumanAndPal.IsChecked == true;
    /// <summary>
    /// Keeps non-aggressive humans out of randomized groups with aggressive humans, warlike Pals or bosses (Non-Aggro
    /// Human Sanity).
    /// </summary>
    public bool SeparateAggroHumans { get; set; } = window.separateAggroHumans.IsChecked == true;
    /// <summary>
    /// Adds boss groups to the randomized overworld areas that are not boss areas (Bosses Everywhere).
    /// </summary>
    public bool BossesEverywhere { get; set; } = window.bossesEverywhere.IsChecked == true;
    /// <summary>
    /// Share in percent of an area's spawn weight that goes to the boss groups of <see cref="BossesEverywhere"/>,
    /// clamped to 1 to 100. At 100 the area holds only the boss groups.
    /// </summary>
    public int BossesEverywhereChance { get; set; } = int.Parse(window.bossesEverywhereChance.Text);
    /// <summary>
    /// Adds boss groups to the randomized dungeon areas that are not boss areas (Bosses Everywhere (Dungeons)).
    /// </summary>
    public bool BossesEverywhereDungeons { get; set; } = window.bossesEverywhereDungeons.IsChecked == true;
    /// <summary>
    /// Share in percent of a dungeon area's spawn weight that goes to the boss groups of
    /// <see cref="BossesEverywhereDungeons"/>, clamped to 1 to 100.
    /// </summary>
    public int BossesEverywhereDungeonsChance { get; set; } = int.Parse(window.bossesEverywhereDungeonsChance.Text);
    /// <summary>Lets randomized overworld eggs hatch boss Pals (Boss Eggs).</summary>
    public bool BossEggs { get; set; } = window.bossEggs.IsChecked == true;
    /// <summary>
    /// Share in percent of an egg's spawn weight that goes to boss Pals when <see cref="BossEggs"/> is set, clamped to
    /// 1 to 100.
    /// </summary>
    public int BossEggsChance { get; set; } = int.Parse(window.bossEggsChance.Text);
    /// <summary>
    /// Keeps flying Pals in randomized groups of their own (Flying Pal Sanity): a group led by a flying Pal gets only
    /// flying members, and other groups get none.
    /// </summary>
    public bool SeparateFlying { get; set; } = window.separateFlying.IsChecked == true;
    /// <summary>Value of the hidden Restrict Predators check box. The randomizer does not read it.</summary>
    public bool PredatorConstraint { get; set; } = window.predatorConstraint.IsChecked == true;
    /// <summary>Allows humans in cages (Allow Caged Humans).</summary>
    public bool AllowCagedHumans { get; set; } = window.allowCagedHumans.IsChecked == true;
    /// <summary>
    /// Leaves the spawner BP_PalSpawner_Sheets_green_A_SheepBall.uasset unrandomized (Lamball At Start).
    /// </summary>
    public bool StartSheepBall { get; set; } = window.startSheepBall.IsChecked == true;
    /// <summary>
    /// Value of the hidden Min 1 Count Solo Pals check box: raises the minimum count of the only member of a
    /// one-species group to at least 1.
    /// </summary>
    public bool MinOneCountSolo { get; set; } = window.minOneCountSolo.IsChecked == true;
    /// <summary>
    /// Highest damage multiplier of non-boss humans (Damage Multiplier Cap: Humans). The saved PalSchema mod lowers the
    /// EnemyInflictDamageRate of each spawned character above its cap to the cap.
    /// </summary>
    public decimal HumanDamageCap { get; set; } = decimal.Parse(window.humanDamageCap.Text);
    /// <summary>Highest damage multiplier of human bosses (Human Bosses).</summary>
    public decimal HumanBossDamageCap { get; set; } = decimal.Parse(window.humanBossDamageCap.Text);
    /// <summary>Highest damage multiplier of Pals whose name starts with "PREDATOR_" (Predators).</summary>
    public decimal PredatorDamageCap { get; set; } = decimal.Parse(window.predatorDamageCap.Text);
    /// <summary>Highest damage multiplier of Pals whose name starts with "RAID_" (Raid Bosses).</summary>
    public decimal RaidDamageCap { get; set; } = decimal.Parse(window.raidDamageCap.Text);
    /// <summary>
    /// Probability type that gives each group a random weight from <see cref="WeightUniformMin"/> to
    /// <see cref="WeightUniformMax"/> (Random Weight Range).
    /// </summary>
    public bool WeightTypeUniform { get; set; } = window.weightTypeUniform.IsChecked == true;
    /// <summary>
    /// Probability type that computes each group's weight from the rarity of its members with
    /// <see cref="WeightCustom"/> (Rarity-Based Weights).
    /// </summary>
    public bool WeightTypeCustom { get; set; } = window.weightTypeCustom.IsChecked == true;
    /// <summary>Lowest random group weight for <see cref="WeightTypeUniform"/>.</summary>
    public int WeightUniformMin { get; set; } = int.Parse(window.weightUniformMin.Text);
    /// <summary>Highest random group weight for <see cref="WeightTypeUniform"/>.</summary>
    public int WeightUniformMax { get; set; } = int.Parse(window.weightUniformMax.Text);
    /// <summary>
    /// Weight per rarity for <see cref="WeightTypeCustom"/>. Indexes 1 to 10 and 20 hold the boxes of the same
    /// number; the other indexes stay 0. Rarities 11 to 19 use the weight of 10 or 20, or a blend of both, by
    /// <see cref="WeightCustomMode"/>. A 0 removes the Pals of that rarity from the spawn pool.
    /// </summary>
    public int[] WeightCustom { get; set; } = ((Func<int[]>)(() => {
        int[] weightCustom = new int[21];
        weightCustom[1] = int.Parse(window.weightCustom1.Text);
        weightCustom[2] = int.Parse(window.weightCustom2.Text);
        weightCustom[3] = int.Parse(window.weightCustom3.Text);
        weightCustom[4] = int.Parse(window.weightCustom4.Text);
        weightCustom[5] = int.Parse(window.weightCustom5.Text);
        weightCustom[6] = int.Parse(window.weightCustom6.Text);
        weightCustom[7] = int.Parse(window.weightCustom7.Text);
        weightCustom[8] = int.Parse(window.weightCustom8.Text);
        weightCustom[9] = int.Parse(window.weightCustom9.Text);
        weightCustom[10] = int.Parse(window.weightCustom10.Text);
        weightCustom[20] = int.Parse(window.weightCustom20.Text);
        return weightCustom;
    }))();
    /// <summary>
    /// How a group's weight is computed from its members, one of the <see cref="GroupWeightMode"/> names (Group Weight
    /// Mode).
    /// </summary>
    public string WeightCustomMode { get; set; } = window.weightCustomMode.Text;
    /// <summary>Rarity the randomizer gives non-boss humans (Human Rarity).</summary>
    public int HumanRarity { get; set; } = int.Parse(window.humanRarity.Text);
    /// <summary>Rarity the randomizer gives human bosses (Human Boss).</summary>
    public int HumanBossRarity { get; set; } = int.Parse(window.humanBossRarity.Text);
    /// <summary>Highest rarity allowed in cages (Max Cage Rarity).</summary>
    public int MaxCageRarity { get; set; } = int.Parse(window.maxCageRarity.Text);
    /// <summary>
    /// Gives the groups of each area with more than one group fixed shares of a total by weight band, day and
    /// night-only groups separately (Convert Weights To Percentages): groups with weights below 5, 10, 16 and 31 and
    /// the rest get about 1, 5, 10, 25 and 59 percent. Used only with <see cref="WeightTypeCustom"/>.
    /// </summary>
    public bool WeightAdjustProbability { get; set; } = window.weightAdjustProbability.IsChecked == true;
    /// <summary>
    /// Computes the rarity-based weight of a group with bosses from its bosses only (Prioritize Boss Rarity).
    /// </summary>
    public bool WeightPrioritizeBoss { get; set; } = window.weightPrioritizeBoss.IsChecked == true;
    /// <summary>Weight multiplier in percent for humans whose AI response is not "Kill_All" (Human Weight).</summary>
    public int HumanWeight { get; set; } = int.Parse(window.humanWeight.Text);
    /// <summary>Weight multiplier in percent for humans whose AI response is "Kill_All" (Aggro Human Weight).</summary>
    public int HumanWeightAggro { get; set; } = int.Parse(window.humanWeightAggro.Text);
    /// <summary>Weight multiplier for night-only groups (Night-Only Weight Multiplier).</summary>
    public decimal WeightNightOnly { get; set; } = decimal.Parse(window.weightNightOnly.Text);
    /// <summary>
    /// How an area's weights are scaled down when their sum overflows, one of the <see cref="Window.OverflowFixMode"/>
    /// names (Int Overflow Fix).
    /// </summary>
    public string OverflowFixMode { get; set; } = window.overflowFixMode.Text;
    /// <summary>Allows normal Pals in the spawn pool (Pals).</summary>
    public bool SpawnPals { get; set; } = window.spawnPals.IsChecked == true;
    /// <summary>Allows aggressive humans in the spawn pool (Humans (Aggressive)).</summary>
    public bool SpawnHumans { get; set; } = window.spawnHumans.IsChecked == true;
    /// <summary>Allows police in the spawn pool (Police).</summary>
    public bool SpawnPolice { get; set; } = window.spawnPolice.IsChecked == true;
    /// <summary>Allows guards in the spawn pool (Guards).</summary>
    public bool SpawnGuards { get; set; } = window.spawnGuards.IsChecked == true;
    /// <summary>Allows item merchants in the spawn pool (Item Merchants).</summary>
    public bool SpawnTraders { get; set; } = window.spawnTraders.IsChecked == true;
    /// <summary>Allows Pal merchants in the spawn pool (Pal Merchants).</summary>
    public bool SpawnPalTraders { get; set; } = window.spawnPalTraders.IsChecked == true;
    /// <summary>Allows tower bosses and their non-boss companions in the spawn pool (Tower Bosses).</summary>
    public bool SpawnTowerBosses { get; set; } = window.spawnTowerBosses.IsChecked == true;
    /// <summary>Allows the boss versions of normal Pals in the spawn pool (Normal Bosses).</summary>
    public bool SpawnAlphas { get; set; } = window.spawnAlphas.IsChecked == true;
    /// <summary>Allows raid bosses in the spawn pool (Raid Bosses).</summary>
    public bool SpawnRaidBosses { get; set; } = window.spawnRaidBosses.IsChecked == true;
    /// <summary>Allows predators in the spawn pool (Predators).</summary>
    public bool SpawnPredators { get; set; } = window.spawnPredators.IsChecked == true;
    /// <summary>Allows human bosses in the spawn pool (Human Bosses).</summary>
    public bool SpawnHumanBosses { get; set; } = window.spawnHumanBosses.IsChecked == true;
    /// <summary>Allows Dr. Brawn in the spawn pool (Dr. Brawn).</summary>
    public bool SpawnSpecial { get; set; } = window.spawnSpecial.IsChecked == true;
    /// <summary>Allows Terraria monsters in the spawn pool (Terraria Monsters).</summary>
    public bool SpawnTerraria { get; set; } = window.spawnTerraria.IsChecked == true;
    /// <summary>Allows Terraria bosses in the spawn pool (Terraria Bosses).</summary>
    public bool SpawnTerrariaBosses { get; set; } = window.spawnTerrariaBosses.IsChecked == true;
    /// <summary>Allows tower humans in the spawn pool (Tower Humans).</summary>
    public bool SpawnTowerHumans { get; set; } = window.spawnTowerHumans.IsChecked == true;
    /// <summary>Allows police Pals in the spawn pool (Police Pals).</summary>
    public bool SpawnPolicePals { get; set; } = window.spawnPolicePals.IsChecked == true;
    /// <summary>Allows the extra humans in the spawn pool (Extra Humans).</summary>
    public bool SpawnUselessHumans { get; set; } = window.spawnUselessHumans.IsChecked == true;
    /// <summary>Allows villagers in the spawn pool (Villagers).</summary>
    public bool SpawnVillagers { get; set; } = window.spawnVillagers.IsChecked == true;
    /// <summary>
    /// Level multiplier in percent for non-boss spawns in overworld areas (Level Adjustment: Overworld).
    /// </summary>
    public int FieldLevel { get; set; } = int.Parse(window.fieldLevel.Text);
    /// <summary>Level multiplier in percent for non-boss spawns in dungeon areas (Dungeon).</summary>
    public int DungeonLevel { get; set; } = int.Parse(window.dungeonLevel.Text);
    /// <summary>Level multiplier in percent for bosses in overworld areas (Overworld Boss).</summary>
    public int FieldBossLevel { get; set; } = int.Parse(window.fieldBossLevel.Text);
    /// <summary>Level multiplier in percent for bosses in dungeon areas (Dungeon Boss).</summary>
    public int DungeonBossLevel { get; set; } = int.Parse(window.dungeonBossLevel.Text);
    /// <summary>Level multiplier in percent for predators in any area (Predator).</summary>
    public int PredatorLevel { get; set; } = int.Parse(window.predatorLevel.Text);
    /// <summary>Level multiplier in percent for caged spawns (Cage). Eggs keep their levels.</summary>
    public int CageLevel { get; set; } = int.Parse(window.cageLevel.Text);
    /// <summary>Applies <see cref="LevelCap"/> (Level Cap). When false, the cap is 80.</summary>
    public bool EnableLevelCap { get; set; } = window.enableLevelCap.IsChecked == true;
    /// <summary>Highest level any spawn can get when <see cref="EnableLevelCap"/> is set.</summary>
    public int LevelCap { get; set; } = int.Parse(window.levelCap.Text);
    /// <summary>
    /// Level of the non-boss companions in a boss group, in percent of the boss's level (w/Boss Level Scale).
    /// </summary>
    public int BossAddLevel { get; set; } = int.Parse(window.bossAddLevel.Text);
    /// <summary>
    /// Applies <see cref="BossAddLevel"/> to the companions in vanilla boss groups too (Enforce Vanilla w/Boss Levels).
    /// </summary>
    public bool ForceAddLevel { get; set; } = window.forceAddLevel.IsChecked == true;
    /// <summary>
    /// How the level multipliers change a level range, one of the <see cref="Window.LevelScaleMode"/> names (Scale
    /// Mode).
    /// </summary>
    public string LevelScaleMode { get; set; } = window.levelScaleMode.Text;
    /// <summary>
    /// Lowest level when <see cref="LevelScaleMode"/> is <see cref="Window.LevelScaleMode.Random"/> (Level Range).
    /// </summary>
    public int RandomLevelMin { get; set; } = int.Parse(window.randomLevelMin.Text);
    /// <summary>
    /// Highest level when <see cref="LevelScaleMode"/> is <see cref="Window.LevelScaleMode.Random"/>.
    /// </summary>
    public int RandomLevelMax { get; set; } = int.Parse(window.randomLevelMax.Text);
    /// <summary>
    /// Lowest count of each member of a new group before the count multiplier (Base Count). Not used with
    /// <see cref="GroupVanilla"/>, which keeps the vanilla counts.
    /// </summary>
    public int BaseCountMin { get; set; } = int.Parse(window.baseCountMin.Text);
    /// <summary>Highest count of each member of a new group before the count multiplier.</summary>
    public int BaseCountMax { get; set; } = int.Parse(window.baseCountMax.Text);
    /// <summary>
    /// Count multiplier in percent for non-boss spawns in overworld areas (Individual Count Multiplier: Overworld).
    /// Cages and eggs keep a count of 1.
    /// </summary>
    public int FieldCount { get; set; } = int.Parse(window.fieldCount.Text);
    /// <summary>Count multiplier in percent for non-boss spawns in dungeon areas (Dungeon).</summary>
    public int DungeonCount { get; set; } = int.Parse(window.dungeonCount.Text);
    /// <summary>Count multiplier in percent for bosses in overworld areas (Overworld Boss).</summary>
    public int FieldBossCount { get; set; } = int.Parse(window.fieldBossCount.Text);
    /// <summary>Count multiplier in percent for bosses in dungeon areas (Dungeon Boss).</summary>
    public int DungeonBossCount { get; set; } = int.Parse(window.dungeonBossCount.Text);
    /// <summary>Count multiplier in percent for predators in any area (Predator).</summary>
    public int PredatorCount { get; set; } = int.Parse(window.predatorCount.Text);
    /// <summary>
    /// Lowest count of a non-boss member after the multiplier, for every member but the first (Count Min/Max).
    /// </summary>
    public int CountClampMin { get; set; } = int.Parse(window.countClampMin.Text);
    /// <summary>Highest count of a non-boss member after the multiplier, for every member but the first.</summary>
    public int CountClampMax { get; set; } = int.Parse(window.countClampMax.Text);
    /// <summary>Lowest count of the first member of a group when it is not a boss (First Pal Min/Max).</summary>
    public int CountClampFirstMin { get; set; } = int.Parse(window.countClampFirstMin.Text);
    /// <summary>Highest count of the first member of a group when it is not a boss.</summary>
    public int CountClampFirstMax { get; set; } = int.Parse(window.countClampFirstMax.Text);
    /// <summary>Lowest count of a boss member, for every member but the first (Boss Min/Max).</summary>
    public int CountClampBossMin { get; set; } = int.Parse(window.countClampBossMin.Text);
    /// <summary>Highest count of a boss member, for every member but the first.</summary>
    public int CountClampBossMax { get; set; } = int.Parse(window.countClampBossMax.Text);
    /// <summary>Lowest count of the first member of a group when it is a boss (First Boss Min/Max).</summary>
    public int CountClampFirstBossMin { get; set; } = int.Parse(window.countClampFirstBossMin.Text);
    /// <summary>Highest count of the first member of a group when it is a boss.</summary>
    public int CountClampFirstBossMax { get; set; } = int.Parse(window.countClampFirstBossMax.Text);
    /// <summary>
    /// Makes groups led by nocturnal Pals night-only in overworld areas (Nocturnal Pals Are Night-Only (Overworld)).
    /// </summary>
    public bool NightOnly { get; set; } = window.nightOnly.IsChecked == true;
    /// <summary>Makes groups led by nocturnal Pals night-only in dungeon areas.</summary>
    public bool NightOnlyDungeons { get; set; } = window.nightOnlyDungeons.IsChecked == true;
    /// <summary>Makes groups led by nocturnal Pals night-only in dungeon boss areas.</summary>
    public bool NightOnlyDungeonBosses { get; set; } = window.nightOnlyDungeonBosses.IsChecked == true;
    /// <summary>Makes groups led by nocturnal Pals night-only in overworld boss areas.</summary>
    public bool NightOnlyBosses { get; set; } = window.nightOnlyBosses.IsChecked == true;
    /// <summary>
    /// Value of the hidden Nocturnal Pals Are Night-Only (Predators) check box. The randomizer does not read it.
    /// </summary>
    public bool NightOnlyPredators { get; set; } = window.nightOnlyPredators.IsChecked == true;
    /// <summary>Hours part of the egg respawn time (Egg Respawn Time). See <see cref="EggRespawnTime"/>.</summary>
    public int EggRespawnHours { get; set; } = int.Parse(window.eggRespawnHours.Text);
    /// <summary>Minutes part of the egg respawn time. See <see cref="EggRespawnTime"/>.</summary>
    public int EggRespawnMinutes { get; set; } = int.Parse(window.eggRespawnMinutes.Text);
    /// <summary>Seconds part of the egg respawn time. See <see cref="EggRespawnTime"/>.</summary>
    public int EggRespawnSeconds { get; set; } = int.Parse(window.eggRespawnSeconds.Text);

    /// <summary>The egg respawn time in minutes.</summary>
    public float EggRespawnTime() =>
        Math.Max(0, EggRespawnHours) * 60 + Math.Max(0, EggRespawnMinutes) + Math.Max(0, EggRespawnSeconds) / 60.0f;

    /// <summary>
    /// Writes every property to the control of the same name on <paramref name="window"/>, then validates the
    /// form. A bool sets IsChecked (a radio button only when true), an array fills the controls named after the
    /// property plus the index, and other values set the text of a text box or combo box. A property without a
    /// control is skipped.
    /// </summary>
    /// <exception cref="Exception">A matching control is neither a text box nor a combo box.</exception>
    public void RestoreToWindow(MainPage window) {
        foreach (var fieldInfo in GetType().GetProperties(BindingFlags.Public | BindingFlags.Instance)) {
            if (fieldInfo.PropertyType == typeof(bool)) {
                AssignIsChecked(window.GetType().GetField(fieldInfo.Name,
                        BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.IgnoreCase)
                    ?.GetValue(window), (bool)fieldInfo.GetValue(this)!);
            } else if (fieldInfo.PropertyType.IsArray) {
                var array = (Array) fieldInfo.GetValue(this)!;

                for (int i = 0; i < array.Length; ++i) {
                    AssignText(window.GetType().GetField($"{fieldInfo.Name}{i}",
                            BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.IgnoreCase)
                        ?.GetValue(window), array.GetValue(i));
                }
            } else {
                AssignText(window.GetType().GetField(fieldInfo.Name,
                        BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.IgnoreCase)
                    ?.GetValue(window), fieldInfo.GetValue(this));
            }

            void AssignIsChecked(object? control, bool value) {
                if (control != null && (value || control is not RadioButton)) {
                    ((ToggleButton)control).IsChecked = value;
                }
            }

            void AssignText(object? control, object? value) {
                if (control != null) {
                    if (control is TextBox textBox) {
                        textBox.Text = $"{value}";
                    } else if (control is ComboBox comboBox) {
                        comboBox.Text = $"{value}";
                    } else {
                        throw new Exception("Unknown control type being restored from template.");
                    }
                }
            }
        }

        window.ValidateFormData();
    }
}

// Needed because the default json writer always adds a decimal point with a trailing zero otherwise
/// <summary>
/// Json.NET converter that writes a <see cref="decimal"/> with <see cref="decimal.ToString()"/>, so a whole number is
/// written without ".0". Reading is not supported.
/// </summary>
public class JsonWriterDecimal : JsonConverter<decimal> {
    /// <inheritdoc/>
    /// <remarks>Not supported: always throws <see cref="NotImplementedException"/>.</remarks>
    public override decimal ReadJson(JsonReader reader, Type objectType, decimal existingValue,
        bool hasExistingValue, JsonSerializer serializer) => throw new NotImplementedException();
    /// <inheritdoc/>
    /// <remarks>Writes the output of <see cref="decimal.ToString()"/> as a raw JSON value.</remarks>
    public override void WriteJson(JsonWriter writer, decimal value, JsonSerializer serializer)
        => writer.WriteRawValue(value.ToString());
}

/// <summary>
/// The page of the main window: the randomizer settings form, the buttons to generate, open the spawn editor and save
/// or apply templates, and the status bar.
/// </summary>
public partial class MainPage : Grid {
    /// <summary>
    /// Path, under the app data folder, of the template that is saved on exit and loaded on start when Auto-Restore
    /// Settings is checked.
    /// </summary>
    public static readonly string AUTO_TEMPLATE_FILENAME = @"Config\AutoSavedTemplate.json";
    /// <summary>The page created last. Set by the constructor.</summary>
    public static MainPage Instance { get; private set; } = null!;
    /// <summary>
    /// The values of the <see cref="GroupWeightMode"/> fields, the items of the Group Weight Mode combo box.
    /// </summary>
    public static readonly string[] GroupWeightModes = [.. typeof(GroupWeightMode)
        .GetFields(BindingFlags.Public | BindingFlags.Static)
        .Select(x => (string) x.GetValue(null)!)];
    /// <summary>
    /// The values of the <see cref="OverflowFixMode"/> fields, the items of the Int Overflow Fix combo box.
    /// </summary>
    public static readonly string[] OverflowFixModes = [.. typeof(OverflowFixMode)
        .GetFields(BindingFlags.Public | BindingFlags.Static)
        .Select(x => (string) x.GetValue(null)!)];
    /// <summary>The values of the <see cref="LevelScaleMode"/> fields, the items of the Scale Mode combo box.</summary>
    public static readonly string[] LevelScaleModes = [.. typeof(LevelScaleMode)
        .GetFields(BindingFlags.Public | BindingFlags.Static)
        .Select(x => (string) x.GetValue(null)!)];
    /// <summary>
    /// Builds the page and hides the form until <paramref name="dataOperation"/> has finished. Then it shows a
    /// random Pal icon and the version, selects the combo box defaults, applies the saved config and, when
    /// Auto-Restore Settings is on, restores the auto-saved template.
    /// </summary>
    /// <param name="dataOperation">The operation that loads the game data.</param>
    public MainPage(DispatcherOperation dataOperation) {
        Instance = this;
        InitializeComponent();
        form.Visibility = Visibility.Collapsed;
        testImage.Visibility = Visibility.Collapsed;
        statusBar.Text = "⌛ Initializing...";
        Dispatcher.BeginInvoke(DispatcherPriority.Input, () => {
            dataOperation.Wait();
            testImage.Source = new BitmapImage(new Uri(Data.PalIcon[Randomize.GetRandomPal()], UriKind.Absolute));
            Version assemblyVersion = Assembly.GetExecutingAssembly().GetName().Version!;
            version.Text =
                $"v{assemblyVersion.Major}.{assemblyVersion.Minor}"
                    + $"{(assemblyVersion.Build != 0 ? $".{assemblyVersion.Build}" : "")}";
            weightCustomMode.SelectedItem = GroupWeightMode.WeightMinimum;
            overflowFixMode.SelectedItem = OverflowFixMode.Dynamic;
            levelScaleMode.SelectedItem = LevelScaleMode.BothLevels;
            ConfigData config = SharedWindow.GetConfig();
            autoSaveTemplate.IsChecked = config.AutoRestoreTemplate;
            outputLog.IsChecked = config.OutputLog;
            Randomize.AutoSaveRestoreBackups = config.AutoSaveRestoreBackups;
            Randomize.AutoSaveGenerationData = config.AutoSaveGenerationData;

            if (config.AutoRestoreTemplate) {
                LoadTemplate(UAssetData.AppDataPath(AUTO_TEMPLATE_FILENAME))?.RestoreToWindow(this);
            }

            testImage.Visibility = Visibility.Visible;
            form.Visibility = Visibility.Visible;
            statusBar.Text = "";
        });
    }

    /// <summary>Returns the window that holds this page.</summary>
    public AppWindow GetWindow() => (AppWindow)Parent;

    /// <summary>Reads a settings template from a JSON file.</summary>
    /// <param name="templatePath">Path of the template file.</param>
    /// <returns>The settings, or null when the file does not exist.</returns>
    public static FormData? LoadTemplate(string templatePath) {
        if (File.Exists(templatePath)) {
            return JsonConvert.DeserializeObject<FormData>(File.ReadAllText(templatePath));
        }

        return null;
    }

    /// <summary>Writes the settings to a JSON file as a template.</summary>
    /// <param name="formData">The settings to write.</param>
    /// <param name="templatePath">Path of the template file.</param>
    /// <returns>Null on success, or the error message after the exception has been logged.</returns>
    public static string? SaveTemplate(FormData formData, string templatePath) {
        try {
            File.WriteAllText(templatePath, JsonConvert.SerializeObject(formData, Formatting.Indented,
                new JsonSerializerSettings { Converters = [new JsonWriterDecimal()] }));
        } catch (Exception e) {
            App.LogException(e);
            return e.Message;
        }

        return null;
    }

    /// <summary>
    /// Corrects every numeric box of the form: an empty or unreadable box gets its default value, and a value
    /// outside its range is set to the nearest bound. A combo box with an unknown text gets its default item.
    /// </summary>
    /// <param name="seed">Default value for an empty Random Seed box.</param>
    public void ValidateFormData(int seed = 0) {
        ValidateNumericText(predatorChance, 0, 30, 100);
        ValidateNumericText(randomSeed, 0, seed);
        ValidateNumericText(groupMin, 1);
        ValidateNumericText(groupMax, int.Parse(groupMin.Text));
        ValidateNumericText(groupMinBoss, 1);
        ValidateNumericText(groupMaxBoss, int.Parse(groupMinBoss.Text));

        ValidateNumericText(humanBossMin, 1, 3, 3);
        ValidateNumericText(humanBossMax, int.Parse(humanBossMin.Text), 3, 3);
        ValidateNumericText(humanBossBossMin, 1, null, int.Parse(humanBossMax.Text));
        ValidateNumericText(humanBossBossMax, int.Parse(humanBossBossMin.Text), null, int.Parse(humanBossMax.Text));
        ValidateNumericText(humanBossPalMin, 0, null, 3);
        ValidateNumericText(humanBossPalMax, int.Parse(humanBossPalMin.Text), null, 3);
        ValidateNumericText(humanBossPalBossMin, 0, null, int.Parse(humanBossPalMax.Text));
        ValidateNumericText(humanBossPalBossMax, int.Parse(humanBossPalBossMin.Text), null,
            int.Parse(humanBossPalMax.Text));

        ValidateNumericText(spawnListSize, 1, 50);
        ValidateNumericText(vanillaPlusChance, 1, 50, 99);
        ValidateNumericText(fieldLevel, 0, 100);
        ValidateNumericText(dungeonLevel, 0, 100);
        ValidateNumericText(fieldBossLevel, 0, 100);
        ValidateNumericText(dungeonBossLevel, 0, 100);
        ValidateNumericText(predatorLevel, 0, 100);
        ValidateNumericText(cageLevel, 0, 100);
        ValidateNumericText(levelCap, 1, 80);
        ValidateNumericText(bossAddLevel, 0, 85);
        ValidateNumericText(randomLevelMin, 1, 1, int.Parse(levelCap.Text));
        ValidateNumericText(randomLevelMax, Math.Max(1, int.Parse(randomLevelMin.Text)), int.Parse(levelCap.Text),
            int.Parse(levelCap.Text));
        ValidateNumericText(rarity67MinLevel, 1, Math.Min(18, int.Parse(levelCap.Text)), int.Parse(levelCap.Text));
        ValidateNumericText(rarity8UpMinLevel, 1, Math.Min(30, int.Parse(levelCap.Text)), int.Parse(levelCap.Text));
        ValidateNumericText(bossesEverywhereChance, 1, 5, 100);
        ValidateNumericText(bossesEverywhereDungeonsChance, 1, 5, 100);
        ValidateNumericText(bossEggsChance, 1, 5, 100);

        ValidateNumericText(humanDamageCap, 0m, 1);
        ValidateNumericText(humanBossDamageCap, 0m, 2);
        ValidateNumericText(predatorDamageCap, 0m, 2);
        ValidateNumericText(raidDamageCap, 0m, 9999);

        ValidateNumericText(weightUniformMin, 1, 10);
        ValidateNumericText(weightUniformMax, int.Parse(weightUniformMin.Text));
        ValidateNumericText(weightCustom1, 0, 60);
        ValidateNumericText(weightCustom2, 0, 60);
        ValidateNumericText(weightCustom3, 0, 60);
        ValidateNumericText(weightCustom4, 0, 25);
        ValidateNumericText(weightCustom5, 0, 25);
        ValidateNumericText(weightCustom6, 0, 10);
        ValidateNumericText(weightCustom7, 0, 10);
        ValidateNumericText(weightCustom8, 0, 5);
        ValidateNumericText(weightCustom9, 0, 1);
        ValidateNumericText(weightCustom10, 0, 1);
        ValidateNumericText(weightCustom20, 0, 1);
        ValidateNumericText(humanRarity, 1, 4, 20);
        ValidateNumericText(humanBossRarity, 1, 5, 20);
        ValidateNumericText(maxCageRarity, 1, 9, 20);
        ValidateNumericText(humanWeight, 0, 100);
        ValidateNumericText(humanWeightAggro, 0, 25);
        ValidateNumericText(weightNightOnly, 0m, 1000);
        ValidateNumericText(baseCountMin, 0, 1);
        ValidateNumericText(baseCountMax, Math.Max(1, int.Parse(baseCountMin.Text)));
        ValidateNumericText(fieldCount, 0, 100);
        ValidateNumericText(dungeonCount, 0, 100);
        ValidateNumericText(fieldBossCount, 0, 100);
        ValidateNumericText(dungeonBossCount, 0, 100);
        ValidateNumericText(predatorCount, 0, 100);
        ValidateNumericText(countClampMin, 0, 0);
        ValidateNumericText(countClampMax, Math.Max(1, int.Parse(countClampMin.Text)));
        ValidateNumericText(countClampFirstMin, 0, 0);
        ValidateNumericText(countClampFirstMax, Math.Max(1, int.Parse(countClampFirstMin.Text)));
        ValidateNumericText(countClampBossMin, 0, 0);
        ValidateNumericText(countClampBossMax, Math.Max(1, int.Parse(countClampBossMin.Text)));
        ValidateNumericText(countClampFirstBossMin, 0, 0);
        ValidateNumericText(countClampFirstBossMax, Math.Max(1, int.Parse(countClampFirstBossMin.Text)));
        ValidateNumericText(eggRespawnHours, 0, 3);
        ValidateNumericText(eggRespawnMinutes, 0, 0);
        ValidateNumericText(eggRespawnSeconds, 0, 0);

        if (!GroupWeightModes.Contains(weightCustomMode.Text)) {
            weightCustomMode.SelectedItem = GroupWeightMode.WeightMinimum;
        }

        if (!OverflowFixModes.Contains(overflowFixMode.Text)) {
            overflowFixMode.SelectedItem = OverflowFixMode.Dynamic;
        }

        if (!LevelScaleModes.Contains(levelScaleMode.Text)) {
            levelScaleMode.SelectedItem = LevelScaleMode.BothLevels;
        }

        static void ValidateNumericText<T>(TextBox textBox, T minValue, T? defaultValue = null, T? maxValue = null)
            where T : struct, INumber<T> {
            defaultValue ??= minValue;

            try {
                if (textBox.Text.Length == 0) {
                    textBox.Text = $"{defaultValue}";
                } else if (T.Parse(textBox.Text, null) < minValue) {
                    textBox.Text = $"{minValue}";
                } else if (maxValue != null && T.Parse(textBox.Text, null) > maxValue) {
                    textBox.Text = $"{maxValue}";
                }
            } catch // FormatException, OverflowException
              {
                textBox.Text = $"{defaultValue}";
            }
        }
    }

    /// <summary>Opens the mod's Nexus Mods page through explorer.exe.</summary>
    private void InfoButton_Click(object sender, RoutedEventArgs e)
        => Process.Start(new ProcessStartInfo("explorer.exe",
            ["https://www.nexusmods.com/palworld/mods/1706"]) { CreateNoWindow = true });

    /// <summary>True while a generation thread runs; <see cref="Randomize_Click"/> ignores clicks meanwhile.</summary>
    private bool generating = false;
    /// <summary>
    /// Starts a generation run on a new thread. Unless No Randomization is selected, it picks a new seed and
    /// writes it to the seed box when the seed is not locked. It validates the form, disables the Generate and
    /// save buttons and shows the progress bar. An exception in the thread is rethrown on the UI thread.
    /// </summary>
    private void Randomize_Click(object sender, RoutedEventArgs e) {
        if (generating) {
            return;
        }

        statusBar.Text = "⏱️ Generating...";
        generating = true;
        generateButton.IsEnabled = false;
        savePalSchema.IsEnabled = false;
        int seed = 0;

        if (methodNone.IsChecked != true) {
            seed = new Random().Next(1000000000);

            if (randomSeedLocked.IsChecked != true) {
                randomSeed.Text = $"{seed}";
            }
        }

        ValidateFormData(seed);
        progressBar.Visibility = Visibility.Visible;
        progressBar.Value = 0;
        new Thread(formData => {
            try {
                Randomize.GeneratePalSpawns((FormData)formData!);

            } catch (Exception e) {
                Dispatcher.BeginInvoke(() => ExceptionDispatchInfo.Capture(e).Throw());
            }

            Dispatcher.Invoke(() => statusBar.Text = "✔️ Generation complete.");
            generating = false;
            Dispatcher.Invoke(() => {
                generateButton.IsEnabled = true;
                savePalSchema.IsEnabled = true;
            });
        }).Start(new FormData(this));
    }

    /// <summary>
    /// Saves the generated spawns as a PalSchema mod through <see cref="PalSpawnPage.SavePalSchema"/>.
    /// </summary>
    private void SavePalSchema_Click(object sender, RoutedEventArgs e) => PalSpawnPage.Instance.SavePalSchema();

    /// <summary>Shows the spawn editor window and focuses it.</summary>
    private void ViewSpawns_Click(object sender, RoutedEventArgs e) {
        PalSpawnPage.Instance.GetWindow().ShowClean();
        PalSpawnPage.Instance.GetWindow().Focus();
    }

    /// <summary>
    /// Asks for a file name and saves the current settings there as a template. Shows an error box if saving fails.
    /// </summary>
    private void SaveTemplate_Click(object sender, RoutedEventArgs e) {
        SaveFileDialog saveDialog = new()
        {
            FileName = $"Pal-Spawn-Randomizer-Template-{DateTime.Now:MM-dd-yy-HH-mm-ss}",
            DefaultExt = ".json",
            Filter = "JavaScript Object Notation|*.json|All files|*.*"
        };

        if (saveDialog.ShowDialog() == true) {
            ValidateFormData();
            string? message = SaveTemplate(new FormData(this)/* { RandomSeedLocked = true }*/, saveDialog.FileName);

            if (message != null) {
                MessageBox.Show(GetWindow(), message, "Failed to Save Template", MessageBoxButton.OK,
                    MessageBoxImage.Error);
            }
        }
    }

    /// <summary>
    /// Asks for a template file and applies it to the form. Reports success or failure in a message box.
    /// </summary>
    private void LoadTemplate_Click(object sender, RoutedEventArgs e) {
        OpenFileDialog openDialog = new()
        {
            DefaultExt = ".json",
            Filter = "JavaScript Object Notation|*.json|All files|*.*"
        };

        if (openDialog.ShowDialog() == true && openDialog.FileName != string.Empty) {
            ValidateFormData();
            FormData? formData = LoadTemplate(openDialog.FileName);

            if (formData != null) {
                formData.RestoreToWindow(this);
                ValidateFormData();
                MessageBox.Show(GetWindow(), "Successfully applied template.", "Template Applied", MessageBoxButton.OK,
                    MessageBoxImage.None);
            } else {
                MessageBox.Show(GetWindow(), "Failed to apply template!", "Apply Template Failed", MessageBoxButton.OK,
                    MessageBoxImage.Error);
            }
        }
    }

    /// <summary>Selects Custom Groups Count when its box gets focus.</summary>
    private void SpawnListSize_GotFocus(object sender, RoutedEventArgs e) => methodCustomSize.IsChecked = true;

    /// <summary>Selects Random Weight Range when one of its boxes gets focus.</summary>
    private void WeightTypeUniform_GotFocus(object sender, RoutedEventArgs e) => weightTypeUniform.IsChecked = true;

    /// <summary>Checks Minimum Level For Rare Pals when one of its boxes gets focus.</summary>
    private void RarityMinLevel_GotFocus(object sender, RoutedEventArgs e) => rarityLevelBoost.IsChecked = true;

    /// <summary>Closes the advanced rarity weight panel when Rarity-Based Weights is deselected.</summary>
    private void WeightTypeCustom_Unchecked(object sender, RoutedEventArgs e) => weightCustomAdvanced.IsChecked = false;

    /// <summary>Selects Rarity-Based Weights when Advanced is pressed.</summary>
    private void WeightCustomAdvanced_Checked(object sender, RoutedEventArgs e) => weightTypeCustom.IsChecked = true;

    /// <summary>Checks Add To Vanilla when its percentage box gets focus.</summary>
    private void VanillaPlusChance_GotFocus(object sender, RoutedEventArgs e) => vanillaPlus.IsChecked = true;

    /// <summary>Checks Bosses Everywhere when its percentage box gets focus.</summary>
    private void BossesEverywhereChance_GotFocus(object sender, RoutedEventArgs e) => bossesEverywhere.IsChecked = true;

    /// <summary>Checks Bosses Everywhere (Dungeons) when its percentage box gets focus.</summary>
    private void BossesEverywhereDungeonsChance_GotFocus(object sender, RoutedEventArgs e)
        => bossesEverywhereDungeons.IsChecked = true;

    /// <summary>Checks Boss Eggs when its percentage box gets focus.</summary>
    private void BossEggsChance_GotFocus(object sender, RoutedEventArgs e) => bossEggs.IsChecked = true;

    /// <summary>
    /// Rejects typed text unless the box text stays empty or a whole number from 1 to 99. See
    /// <see cref="SharedWindow.PositiveIntSize2_PreviewTextInput"/>.
    /// </summary>
    private void PositiveIntSize2_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.PositiveIntSize2_PreviewTextInput(sender, e);
    /// <summary>
    /// Cancels a paste unless the box text stays empty or a whole number from 1 to 99. See
    /// <see cref="SharedWindow.PositiveIntSize2_Pasting"/>.
    /// </summary>
    private void PositiveIntSize2_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.PositiveIntSize2_Pasting(sender, e);
    /// <summary>
    /// Rejects typed text unless the box text stays empty or a whole number from 1 to 100. See
    /// <see cref="SharedWindow.PositiveIntPercent_PreviewTextInput"/>.
    /// </summary>
    private void PositiveIntPercent_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.PositiveIntPercent_PreviewTextInput(sender, e);
    /// <summary>
    /// Cancels a paste unless the box text stays empty or a whole number from 1 to 100. See
    /// <see cref="SharedWindow.PositiveIntPercent_Pasting"/>.
    /// </summary>
    private void PositiveIntPercent_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.PositiveIntPercent_Pasting(sender, e);
    /// <summary>
    /// Rejects typed text unless the box text stays empty or a whole number from 1 to 999. See
    /// <see cref="SharedWindow.PositiveIntSize3_PreviewTextInput"/>.
    /// </summary>
    private void PositiveIntSize3_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.PositiveIntSize3_PreviewTextInput(sender, e);
    /// <summary>
    /// Cancels a paste unless the box text stays empty or a whole number from 1 to 999. See
    /// <see cref="SharedWindow.PositiveIntSize3_Pasting"/>.
    /// </summary>
    private void PositiveIntSize3_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.PositiveIntSize3_Pasting(sender, e);
    /// <summary>
    /// Rejects typed text unless the box text stays empty or a whole number from 1 to 9999. See
    /// <see cref="SharedWindow.PositiveIntSize4_PreviewTextInput"/>.
    /// </summary>
    private void PositiveIntSize4_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.PositiveIntSize4_PreviewTextInput(sender, e);
    /// <summary>
    /// Cancels a paste unless the box text stays empty or a whole number from 1 to 9999. See
    /// <see cref="SharedWindow.PositiveIntSize4_Pasting"/>.
    /// </summary>
    private void PositiveIntSize4_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.PositiveIntSize4_Pasting(sender, e);
    /// <summary>
    /// Rejects typed text unless the box text stays empty or a whole number from 0 to 99. See
    /// <see cref="SharedWindow.NonNegIntSize2_PreviewTextInput"/>.
    /// </summary>
    private void NonNegIntSize2_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.NonNegIntSize2_PreviewTextInput(sender, e);
    /// <summary>
    /// Cancels a paste unless the box text stays empty or a whole number from 0 to 99. See
    /// <see cref="SharedWindow.NonNegIntSize2_Pasting"/>.
    /// </summary>
    private void NonNegIntSize2_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.NonNegIntSize2_Pasting(sender, e);
    /// <summary>
    /// Rejects typed text unless the box text stays empty or a whole number from 0 to 100. See
    /// <see cref="SharedWindow.NonNegIntPercent_PreviewTextInput"/>.
    /// </summary>
    private void NonNegIntPercent_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.NonNegIntPercent_PreviewTextInput(sender, e);
    /// <summary>
    /// Cancels a paste unless the box text stays empty or a whole number from 0 to 100. See
    /// <see cref="SharedWindow.NonNegIntPercent_Pasting"/>.
    /// </summary>
    private void NonNegIntPercent_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.NonNegIntPercent_Pasting(sender, e);
    /// <summary>
    /// Rejects typed text unless the box text stays empty or a whole number from 0 to 999. See
    /// <see cref="SharedWindow.NonNegIntSize3_PreviewTextInput"/>.
    /// </summary>
    private void NonNegIntSize3_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.NonNegIntSize3_PreviewTextInput(sender, e);
    /// <summary>
    /// Cancels a paste unless the box text stays empty or a whole number from 0 to 999. See
    /// <see cref="SharedWindow.NonNegIntSize3_Pasting"/>.
    /// </summary>
    private void NonNegIntSize3_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.NonNegIntSize3_Pasting(sender, e);
    /// <summary>
    /// Rejects typed text unless the box text stays empty or a whole number from 0 to 9999. See
    /// <see cref="SharedWindow.NonNegIntSize4_PreviewTextInput"/>.
    /// </summary>
    private void NonNegIntSize4_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.NonNegIntSize4_PreviewTextInput(sender, e);
    /// <summary>
    /// Cancels a paste unless the box text stays empty or a whole number from 0 to 9999. See
    /// <see cref="SharedWindow.NonNegIntSize4_Pasting"/>.
    /// </summary>
    private void NonNegIntSize4_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.NonNegIntSize4_Pasting(sender, e);
    /// <summary>
    /// Rejects typed text unless the box text stays empty or a whole number from 0 to 99999. See
    /// <see cref="SharedWindow.NonNegIntSize5_PreviewTextInput"/>.
    /// </summary>
    private void NonNegIntSize5_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.NonNegIntSize5_PreviewTextInput(sender, e);
    /// <summary>
    /// Cancels a paste unless the box text stays empty or a whole number from 0 to 99999. See
    /// <see cref="SharedWindow.NonNegIntSize5_Pasting"/>.
    /// </summary>
    private void NonNegIntSize5_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.NonNegIntSize5_Pasting(sender, e);
    /// <summary>
    /// Rejects typed text unless the box text stays empty or a whole number from 0 to 999999999. See
    /// <see cref="SharedWindow.NonNegIntSize9_PreviewTextInput"/>.
    /// </summary>
    private void NonNegIntSize9_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.NonNegIntSize9_PreviewTextInput(sender, e);
    /// <summary>
    /// Cancels a paste unless the box text stays empty or a whole number from 0 to 999999999. See
    /// <see cref="SharedWindow.NonNegIntSize9_Pasting"/>.
    /// </summary>
    private void NonNegIntSize9_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.NonNegIntSize9_Pasting(sender, e);
    /// <summary>
    /// Rejects typed text unless the box text stays empty or a non-negative number of up to 5 digits and at most 6
    /// characters (5 if it ends in the point). See <see cref="SharedWindow.NonNegDecSize5_PreviewTextInput"/>.
    /// </summary>
    private void NonNegDecSize5_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.NonNegDecSize5_PreviewTextInput(sender, e);
    /// <summary>
    /// Cancels a paste unless the box text stays empty or a non-negative number of up to 5 digits and at most 6
    /// characters (5 if it ends in the point). See <see cref="SharedWindow.NonNegDecSize5_Pasting"/>.
    /// </summary>
    private void NonNegDecSize5_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.NonNegDecSize5_Pasting(sender, e);
}