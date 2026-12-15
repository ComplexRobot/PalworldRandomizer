namespace PalworldRandomizer.Core.Randomizer;

/// <summary>
/// The internal names of the randomizer settings that the code reads or writes, as the <c>name</c> fields of
/// <c>Metadata/Settings.yaml</c> have them. Each constant holds its own name.
/// </summary>
public static class SettingNames {
    /// <summary>The internal name of the setting <c>RandomSeed</c>.</summary>
    public const string RandomSeed = nameof(RandomSeed);
    /// <summary>The internal name of the setting <c>RandomizeField</c>.</summary>
    public const string RandomizeField = nameof(RandomizeField);
    /// <summary>The internal name of the setting <c>RandomizeDungeons</c>.</summary>
    public const string RandomizeDungeons = nameof(RandomizeDungeons);
    /// <summary>The internal name of the setting <c>RandomizeDungeonBosses</c>.</summary>
    public const string RandomizeDungeonBosses = nameof(RandomizeDungeonBosses);
    /// <summary>The internal name of the setting <c>RandomizeFieldBosses</c>.</summary>
    public const string RandomizeFieldBosses = nameof(RandomizeFieldBosses);
    /// <summary>The internal name of the setting <c>RandomizeCages</c>.</summary>
    public const string RandomizeCages = nameof(RandomizeCages);
    /// <summary>The internal name of the setting <c>RandomizeEggs</c>.</summary>
    public const string RandomizeEggs = nameof(RandomizeEggs);
    /// <summary>The internal name of the setting <c>RandomizeAllArea</c>.</summary>
    public const string RandomizeAllArea = nameof(RandomizeAllArea);
    /// <summary>The internal name of the setting <c>RandomizeSingleSpawns</c>.</summary>
    public const string RandomizeSingleSpawns = nameof(RandomizeSingleSpawns);
    /// <summary>The internal name of the setting <c>RandomizeHumanBosses</c>.</summary>
    public const string RandomizeHumanBosses = nameof(RandomizeHumanBosses);
    /// <summary>The internal name of the setting <c>RandomizeHumanBossesPals</c>.</summary>
    public const string RandomizeHumanBossesPals = nameof(RandomizeHumanBossesPals);
    /// <summary>The internal name of the setting <c>EqualizeAreaRarity</c>.</summary>
    public const string EqualizeAreaRarity = nameof(EqualizeAreaRarity);
    /// <summary>The internal name of the setting <c>MethodFull</c>.</summary>
    public const string MethodFull = nameof(MethodFull);
    /// <summary>The internal name of the setting <c>MethodCustomSize</c>.</summary>
    public const string MethodCustomSize = nameof(MethodCustomSize);
    /// <summary>The internal name of the setting <c>SpawnListSize</c>.</summary>
    public const string SpawnListSize = nameof(SpawnListSize);
    /// <summary>The internal name of the setting <c>MethodGlobalSwap</c>.</summary>
    public const string MethodGlobalSwap = nameof(MethodGlobalSwap);
    /// <summary>The internal name of the setting <c>MethodNone</c>.</summary>
    public const string MethodNone = nameof(MethodNone);
    /// <summary>The internal name of the setting <c>VanillaPlus</c>.</summary>
    public const string VanillaPlus = nameof(VanillaPlus);
    /// <summary>The internal name of the setting <c>VanillaPlusChance</c>.</summary>
    public const string VanillaPlusChance = nameof(VanillaPlusChance);
    /// <summary>The internal name of the setting <c>VanillaMerge</c>.</summary>
    public const string VanillaMerge = nameof(VanillaMerge);
    /// <summary>The internal name of the setting <c>VanillaPlusFilter</c>.</summary>
    public const string VanillaPlusFilter = nameof(VanillaPlusFilter);
    /// <summary>The internal name of the setting <c>VanillaMergeFilter</c>.</summary>
    public const string VanillaMergeFilter = nameof(VanillaMergeFilter);
    /// <summary>The internal name of the setting <c>GroupVanilla</c>.</summary>
    public const string GroupVanilla = nameof(GroupVanilla);
    /// <summary>The internal name of the setting <c>GroupRandom</c>.</summary>
    public const string GroupRandom = nameof(GroupRandom);
    /// <summary>The internal name of the setting <c>FieldBossExtended</c>.</summary>
    public const string FieldBossExtended = nameof(FieldBossExtended);
    /// <summary>The internal name of the setting <c>GroupMin</c>.</summary>
    public const string GroupMin = nameof(GroupMin);
    /// <summary>The internal name of the setting <c>GroupMax</c>.</summary>
    public const string GroupMax = nameof(GroupMax);
    /// <summary>The internal name of the setting <c>GroupMinBoss</c>.</summary>
    public const string GroupMinBoss = nameof(GroupMinBoss);
    /// <summary>The internal name of the setting <c>GroupMaxBoss</c>.</summary>
    public const string GroupMaxBoss = nameof(GroupMaxBoss);
    /// <summary>The internal name of the setting <c>MultiBoss</c>.</summary>
    public const string MultiBoss = nameof(MultiBoss);
    /// <summary>The internal name of the setting <c>VanillaRestrict</c>.</summary>
    public const string VanillaRestrict = nameof(VanillaRestrict);
    /// <summary>The internal name of the setting <c>HumanBossMin</c>.</summary>
    public const string HumanBossMin = nameof(HumanBossMin);
    /// <summary>The internal name of the setting <c>HumanBossMax</c>.</summary>
    public const string HumanBossMax = nameof(HumanBossMax);
    /// <summary>The internal name of the setting <c>HumanBossBossMin</c>.</summary>
    public const string HumanBossBossMin = nameof(HumanBossBossMin);
    /// <summary>The internal name of the setting <c>HumanBossBossMax</c>.</summary>
    public const string HumanBossBossMax = nameof(HumanBossBossMax);
    /// <summary>The internal name of the setting <c>HumanBossPalMin</c>.</summary>
    public const string HumanBossPalMin = nameof(HumanBossPalMin);
    /// <summary>The internal name of the setting <c>HumanBossPalMax</c>.</summary>
    public const string HumanBossPalMax = nameof(HumanBossPalMax);
    /// <summary>The internal name of the setting <c>HumanBossPalBossMin</c>.</summary>
    public const string HumanBossPalBossMin = nameof(HumanBossPalBossMin);
    /// <summary>The internal name of the setting <c>HumanBossPalBossMax</c>.</summary>
    public const string HumanBossPalBossMax = nameof(HumanBossPalBossMax);
    /// <summary>The internal name of the setting <c>RarityLevelBoost</c>.</summary>
    public const string RarityLevelBoost = nameof(RarityLevelBoost);
    /// <summary>The internal name of the setting <c>Rarity67MinLevel</c>.</summary>
    public const string Rarity67MinLevel = nameof(Rarity67MinLevel);
    /// <summary>The internal name of the setting <c>Rarity8UpMinLevel</c>.</summary>
    public const string Rarity8UpMinLevel = nameof(Rarity8UpMinLevel);
    /// <summary>The internal name of the setting <c>Rarity9UpBossOnly</c>.</summary>
    public const string Rarity9UpBossOnly = nameof(Rarity9UpBossOnly);
    /// <summary>The internal name of the setting <c>Rarity8UpSolo</c>.</summary>
    public const string Rarity8UpSolo = nameof(Rarity8UpSolo);
    /// <summary>The internal name of the setting <c>Rarity8UpSanity</c>.</summary>
    public const string Rarity8UpSanity = nameof(Rarity8UpSanity);
    /// <summary>The internal name of the setting <c>MixHumanAndPal</c>.</summary>
    public const string MixHumanAndPal = nameof(MixHumanAndPal);
    /// <summary>The internal name of the setting <c>SeparateAggroHumans</c>.</summary>
    public const string SeparateAggroHumans = nameof(SeparateAggroHumans);
    /// <summary>The internal name of the setting <c>BossesEverywhere</c>.</summary>
    public const string BossesEverywhere = nameof(BossesEverywhere);
    /// <summary>The internal name of the setting <c>BossesEverywhereChance</c>.</summary>
    public const string BossesEverywhereChance = nameof(BossesEverywhereChance);
    /// <summary>The internal name of the setting <c>BossesEverywhereDungeons</c>.</summary>
    public const string BossesEverywhereDungeons = nameof(BossesEverywhereDungeons);
    /// <summary>The internal name of the setting <c>BossesEverywhereDungeonsChance</c>.</summary>
    public const string BossesEverywhereDungeonsChance = nameof(BossesEverywhereDungeonsChance);
    /// <summary>The internal name of the setting <c>BossEggs</c>.</summary>
    public const string BossEggs = nameof(BossEggs);
    /// <summary>The internal name of the setting <c>BossEggsChance</c>.</summary>
    public const string BossEggsChance = nameof(BossEggsChance);
    /// <summary>The internal name of the setting <c>SeparateFlying</c>.</summary>
    public const string SeparateFlying = nameof(SeparateFlying);
    /// <summary>The internal name of the setting <c>AllowCagedHumans</c>.</summary>
    public const string AllowCagedHumans = nameof(AllowCagedHumans);
    /// <summary>The internal name of the setting <c>StartSheepBall</c>.</summary>
    public const string StartSheepBall = nameof(StartSheepBall);
    /// <summary>The internal name of the setting <c>MinOneCountSolo</c>.</summary>
    public const string MinOneCountSolo = nameof(MinOneCountSolo);
    /// <summary>The internal name of the setting <c>HumanDamageCap</c>.</summary>
    public const string HumanDamageCap = nameof(HumanDamageCap);
    /// <summary>The internal name of the setting <c>HumanBossDamageCap</c>.</summary>
    public const string HumanBossDamageCap = nameof(HumanBossDamageCap);
    /// <summary>The internal name of the setting <c>PredatorDamageCap</c>.</summary>
    public const string PredatorDamageCap = nameof(PredatorDamageCap);
    /// <summary>The internal name of the setting <c>RaidDamageCap</c>.</summary>
    public const string RaidDamageCap = nameof(RaidDamageCap);
    /// <summary>The internal name of the setting <c>WeightTypeUniform</c>.</summary>
    public const string WeightTypeUniform = nameof(WeightTypeUniform);
    /// <summary>The internal name of the setting <c>WeightTypeCustom</c>.</summary>
    public const string WeightTypeCustom = nameof(WeightTypeCustom);
    /// <summary>The internal name of the setting <c>WeightUniformMin</c>.</summary>
    public const string WeightUniformMin = nameof(WeightUniformMin);
    /// <summary>The internal name of the setting <c>WeightUniformMax</c>.</summary>
    public const string WeightUniformMax = nameof(WeightUniformMax);
    /// <summary>The internal name of the setting <c>WeightCustom</c>.</summary>
    public const string WeightCustom = nameof(WeightCustom);
    /// <summary>The internal name of the setting <c>WeightCustomMode</c>.</summary>
    public const string WeightCustomMode = nameof(WeightCustomMode);
    /// <summary>The internal name of the setting <c>HumanRarity</c>.</summary>
    public const string HumanRarity = nameof(HumanRarity);
    /// <summary>The internal name of the setting <c>HumanBossRarity</c>.</summary>
    public const string HumanBossRarity = nameof(HumanBossRarity);
    /// <summary>The internal name of the setting <c>MaxCageRarity</c>.</summary>
    public const string MaxCageRarity = nameof(MaxCageRarity);
    /// <summary>The internal name of the setting <c>WeightAdjustProbability</c>.</summary>
    public const string WeightAdjustProbability = nameof(WeightAdjustProbability);
    /// <summary>The internal name of the setting <c>WeightPrioritizeBoss</c>.</summary>
    public const string WeightPrioritizeBoss = nameof(WeightPrioritizeBoss);
    /// <summary>The internal name of the setting <c>HumanWeight</c>.</summary>
    public const string HumanWeight = nameof(HumanWeight);
    /// <summary>The internal name of the setting <c>HumanWeightAggro</c>.</summary>
    public const string HumanWeightAggro = nameof(HumanWeightAggro);
    /// <summary>The internal name of the setting <c>WeightNightOnly</c>.</summary>
    public const string WeightNightOnly = nameof(WeightNightOnly);
    /// <summary>The internal name of the setting <c>OverflowFixMode</c>.</summary>
    public const string OverflowFixMode = nameof(OverflowFixMode);
    /// <summary>The internal name of the setting <c>SpawnPals</c>.</summary>
    public const string SpawnPals = nameof(SpawnPals);
    /// <summary>The internal name of the setting <c>SpawnHumans</c>.</summary>
    public const string SpawnHumans = nameof(SpawnHumans);
    /// <summary>The internal name of the setting <c>SpawnPolice</c>.</summary>
    public const string SpawnPolice = nameof(SpawnPolice);
    /// <summary>The internal name of the setting <c>SpawnGuards</c>.</summary>
    public const string SpawnGuards = nameof(SpawnGuards);
    /// <summary>The internal name of the setting <c>SpawnTraders</c>.</summary>
    public const string SpawnTraders = nameof(SpawnTraders);
    /// <summary>The internal name of the setting <c>SpawnPalTraders</c>.</summary>
    public const string SpawnPalTraders = nameof(SpawnPalTraders);
    /// <summary>The internal name of the setting <c>SpawnTowerBosses</c>.</summary>
    public const string SpawnTowerBosses = nameof(SpawnTowerBosses);
    /// <summary>The internal name of the setting <c>SpawnAlphas</c>.</summary>
    public const string SpawnAlphas = nameof(SpawnAlphas);
    /// <summary>The internal name of the setting <c>SpawnRaidBosses</c>.</summary>
    public const string SpawnRaidBosses = nameof(SpawnRaidBosses);
    /// <summary>The internal name of the setting <c>SpawnPredators</c>.</summary>
    public const string SpawnPredators = nameof(SpawnPredators);
    /// <summary>The internal name of the setting <c>SpawnHumanBosses</c>.</summary>
    public const string SpawnHumanBosses = nameof(SpawnHumanBosses);
    /// <summary>The internal name of the setting <c>SpawnSpecial</c>.</summary>
    public const string SpawnSpecial = nameof(SpawnSpecial);
    /// <summary>The internal name of the setting <c>SpawnTerraria</c>.</summary>
    public const string SpawnTerraria = nameof(SpawnTerraria);
    /// <summary>The internal name of the setting <c>SpawnTerrariaBosses</c>.</summary>
    public const string SpawnTerrariaBosses = nameof(SpawnTerrariaBosses);
    /// <summary>The internal name of the setting <c>SpawnTowerHumans</c>.</summary>
    public const string SpawnTowerHumans = nameof(SpawnTowerHumans);
    /// <summary>The internal name of the setting <c>SpawnPolicePals</c>.</summary>
    public const string SpawnPolicePals = nameof(SpawnPolicePals);
    /// <summary>The internal name of the setting <c>SpawnUselessHumans</c>.</summary>
    public const string SpawnUselessHumans = nameof(SpawnUselessHumans);
    /// <summary>The internal name of the setting <c>SpawnVillagers</c>.</summary>
    public const string SpawnVillagers = nameof(SpawnVillagers);
    /// <summary>The internal name of the setting <c>FieldLevel</c>.</summary>
    public const string FieldLevel = nameof(FieldLevel);
    /// <summary>The internal name of the setting <c>DungeonLevel</c>.</summary>
    public const string DungeonLevel = nameof(DungeonLevel);
    /// <summary>The internal name of the setting <c>FieldBossLevel</c>.</summary>
    public const string FieldBossLevel = nameof(FieldBossLevel);
    /// <summary>The internal name of the setting <c>DungeonBossLevel</c>.</summary>
    public const string DungeonBossLevel = nameof(DungeonBossLevel);
    /// <summary>The internal name of the setting <c>PredatorLevel</c>.</summary>
    public const string PredatorLevel = nameof(PredatorLevel);
    /// <summary>The internal name of the setting <c>CageLevel</c>.</summary>
    public const string CageLevel = nameof(CageLevel);
    /// <summary>The internal name of the setting <c>EnableLevelCap</c>.</summary>
    public const string EnableLevelCap = nameof(EnableLevelCap);
    /// <summary>The internal name of the setting <c>LevelCap</c>.</summary>
    public const string LevelCap = nameof(LevelCap);
    /// <summary>The internal name of the setting <c>BossAddLevel</c>.</summary>
    public const string BossAddLevel = nameof(BossAddLevel);
    /// <summary>The internal name of the setting <c>ForceAddLevel</c>.</summary>
    public const string ForceAddLevel = nameof(ForceAddLevel);
    /// <summary>The internal name of the setting <c>LevelScaleMode</c>.</summary>
    public const string LevelScaleMode = nameof(LevelScaleMode);
    /// <summary>The internal name of the setting <c>RandomLevelMin</c>.</summary>
    public const string RandomLevelMin = nameof(RandomLevelMin);
    /// <summary>The internal name of the setting <c>RandomLevelMax</c>.</summary>
    public const string RandomLevelMax = nameof(RandomLevelMax);
    /// <summary>The internal name of the setting <c>BaseCountMin</c>.</summary>
    public const string BaseCountMin = nameof(BaseCountMin);
    /// <summary>The internal name of the setting <c>BaseCountMax</c>.</summary>
    public const string BaseCountMax = nameof(BaseCountMax);
    /// <summary>The internal name of the setting <c>FieldCount</c>.</summary>
    public const string FieldCount = nameof(FieldCount);
    /// <summary>The internal name of the setting <c>DungeonCount</c>.</summary>
    public const string DungeonCount = nameof(DungeonCount);
    /// <summary>The internal name of the setting <c>FieldBossCount</c>.</summary>
    public const string FieldBossCount = nameof(FieldBossCount);
    /// <summary>The internal name of the setting <c>DungeonBossCount</c>.</summary>
    public const string DungeonBossCount = nameof(DungeonBossCount);
    /// <summary>The internal name of the setting <c>PredatorCount</c>.</summary>
    public const string PredatorCount = nameof(PredatorCount);
    /// <summary>The internal name of the setting <c>CountClampMin</c>.</summary>
    public const string CountClampMin = nameof(CountClampMin);
    /// <summary>The internal name of the setting <c>CountClampMax</c>.</summary>
    public const string CountClampMax = nameof(CountClampMax);
    /// <summary>The internal name of the setting <c>CountClampFirstMin</c>.</summary>
    public const string CountClampFirstMin = nameof(CountClampFirstMin);
    /// <summary>The internal name of the setting <c>CountClampFirstMax</c>.</summary>
    public const string CountClampFirstMax = nameof(CountClampFirstMax);
    /// <summary>The internal name of the setting <c>CountClampBossMin</c>.</summary>
    public const string CountClampBossMin = nameof(CountClampBossMin);
    /// <summary>The internal name of the setting <c>CountClampBossMax</c>.</summary>
    public const string CountClampBossMax = nameof(CountClampBossMax);
    /// <summary>The internal name of the setting <c>CountClampFirstBossMin</c>.</summary>
    public const string CountClampFirstBossMin = nameof(CountClampFirstBossMin);
    /// <summary>The internal name of the setting <c>CountClampFirstBossMax</c>.</summary>
    public const string CountClampFirstBossMax = nameof(CountClampFirstBossMax);
    /// <summary>The internal name of the setting <c>NightOnly</c>.</summary>
    public const string NightOnly = nameof(NightOnly);
    /// <summary>The internal name of the setting <c>NightOnlyDungeons</c>.</summary>
    public const string NightOnlyDungeons = nameof(NightOnlyDungeons);
    /// <summary>The internal name of the setting <c>NightOnlyDungeonBosses</c>.</summary>
    public const string NightOnlyDungeonBosses = nameof(NightOnlyDungeonBosses);
    /// <summary>The internal name of the setting <c>NightOnlyBosses</c>.</summary>
    public const string NightOnlyBosses = nameof(NightOnlyBosses);
    /// <summary>The internal name of the setting <c>EggRespawnHours</c>.</summary>
    public const string EggRespawnHours = nameof(EggRespawnHours);
    /// <summary>The internal name of the setting <c>EggRespawnMinutes</c>.</summary>
    public const string EggRespawnMinutes = nameof(EggRespawnMinutes);
    /// <summary>The internal name of the setting <c>EggRespawnSeconds</c>.</summary>
    public const string EggRespawnSeconds = nameof(EggRespawnSeconds);
}