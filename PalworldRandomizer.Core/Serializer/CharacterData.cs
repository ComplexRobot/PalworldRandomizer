using CUE4Parse.UE4.Assets.Objects;
using CUE4Parse.UE4.Assets.Objects.Properties;
using CUE4Parse.Utils;
using PalworldRandomizer.Core.PalworldDefinitions;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// One row of the DT_PalMonsterParameter or DT_PalHumanParameter data table. Each property is read from the column of
/// the same name when the object is built. Name columns that hold None become null, and enum values lose their enum
/// type prefix.
/// </summary>
public class CharacterData(List<FPropertyTag> properties) : StructData {
    /// <summary>ID of the text that replaces the character's default name; null when the column is None.</summary>
    public string? OverrideNameTextId { get; set; }
        = NullCheck(((NameProperty)FindProp(properties, CharacterColumns.OverrideNameTextId).Tag!).Value);
    /// <summary>ID of the text placed before the character's name; null when the column is None.</summary>
    public string? NamePrefixId { get; set; }
        = NullCheck(((NameProperty)FindProp(properties, CharacterColumns.NamePrefixId).Tag!).Value);
    /// <summary>ID of the text that replaces the partner skill's name; null when the column is None.</summary>
    public string? OverridePartnerSkillNameTextId { get; set; }
        = NullCheck(((NameProperty)FindProp(properties, CharacterColumns.OverridePartnerSkillNameTextId).Tag!).Value);
    /// <summary>ID of the text that replaces the partner skill's description; null when the column is None.</summary>
    public string? OverridePartnerSkillDescTextId { get; set; }
        = NullCheck(((NameProperty)FindProp(properties, CharacterColumns.OverridePartnerSkillDescTextId).Tag!).Value);
    /// <summary><see langword="true"/> for a pal, <see langword="false"/> for a human character.</summary>
    public bool IsPal { get; set; } = ((BoolProperty)FindProp(properties, CharacterColumns.IsPal).Tag!).Value;
    /// <summary>Species ID from the tribe enum, without the enum type prefix.</summary>
    public string? Tribe { get; set; }
        = NullCheck(((EnumProperty)FindProp(properties, CharacterColumns.Tribe).Tag!).Value)?.SubstringAfterLast(':');
    /// <summary>Name of the blueprint class the character uses; null when the column is None.</summary>
    public string? BPClass { get; set; }
        = NullCheck(((NameProperty)FindProp(properties, CharacterColumns.BPClass).Tag!).Value);
    /// <summary>Number of the character in the Paldeck (Zukan).</summary>
    public int ZukanIndex { get; set; } = ((IntProperty)FindProp(properties, CharacterColumns.ZukanIndex).Tag!).Value;
    /// <summary>Letter or text appended to the Paldeck number to tell variants apart.</summary>
    public string? ZukanIndexSuffix { get; set; }
        = ((StrProperty)FindProp(properties, CharacterColumns.ZukanIndexSuffix).Tag!).Value;
    /// <summary>Size category enum value, without the enum type prefix.</summary>
    public string? Size { get; set; }
        = NullCheck(((EnumProperty)FindProp(properties, CharacterColumns.Size).Tag!).Value)?.SubstringAfterLast(':');
    /// <summary>Rarity value of the character.</summary>
    public int Rarity { get; set; } = ((IntProperty)FindProp(properties, CharacterColumns.Rarity).Tag!).Value;
    /// <summary>First element type enum value, without the enum type prefix.</summary>
    public string? ElementType1 { get; set; }
        = NullCheck(((EnumProperty)FindProp(properties, CharacterColumns.ElementType1).Tag!).Value)
            ?.SubstringAfterLast(':');
    /// <summary>Second element type enum value, without the enum type prefix.</summary>
    public string? ElementType2 { get; set; }
        = NullCheck(((EnumProperty)FindProp(properties, CharacterColumns.ElementType2).Tag!).Value)
            ?.SubstringAfterLast(':');
    /// <summary>Body type category enum value, without the enum type prefix.</summary>
    public string? GenusCategory { get; set; }
        = NullCheck(((EnumProperty)FindProp(properties, CharacterColumns.GenusCategory).Tag!).Value)
            ?.SubstringAfterLast(':');
    /// <summary>Faction enum value, without the enum type prefix.</summary>
    public string? Organization { get; set; }
        = NullCheck(((EnumProperty)FindProp(properties, CharacterColumns.Organization).Tag!).Value)
            ?.SubstringAfterLast(':');
    /// <summary>Weapon type enum value, without the enum type prefix.</summary>
    public string? Weapon { get; set; }
        = NullCheck(((EnumProperty)FindProp(properties, CharacterColumns.Weapon).Tag!).Value)?.SubstringAfterLast(':');
    /// <summary>Whether the character holds a weapon.</summary>
    public bool WeaponEquip { get; set; }
        = ((BoolProperty)FindProp(properties, CharacterColumns.WeaponEquip).Tag!).Value;
    /// <summary>Base health stat.</summary>
    public int HP { get; set; } = ((IntProperty)FindProp(properties, CharacterColumns.HP).Tag!).Value;
    /// <summary>Base melee attack stat.</summary>
    public int MeleeAttack { get; set; } = ((IntProperty)FindProp(properties, CharacterColumns.MeleeAttack).Tag!).Value;
    /// <summary>Base ranged attack stat.</summary>
    public int ShotAttack { get; set; } = ((IntProperty)FindProp(properties, CharacterColumns.ShotAttack).Tag!).Value;
    /// <summary>Base defense stat.</summary>
    public int Defense { get; set; } = ((IntProperty)FindProp(properties, CharacterColumns.Defense).Tag!).Value;
    /// <summary>Base support stat.</summary>
    public int Support { get; set; } = ((IntProperty)FindProp(properties, CharacterColumns.Support).Tag!).Value;
    /// <summary>Base work speed stat.</summary>
    public int CraftSpeed { get; set; } = ((IntProperty)FindProp(properties, CharacterColumns.CraftSpeed).Tag!).Value;
    /// <summary>Value of the row's Friendship_HP column, a health factor tied to the friendship level.</summary>
    public float Friendship_HP { get; set; }
        = ((FloatProperty)FindProp(properties, CharacterColumns.Friendship_HP).Tag!).Value;
    /// <summary>
    /// Value of the row's Friendship_ShotAttack column, a ranged attack factor tied to the friendship level.
    /// </summary>
    public float Friendship_ShotAttack { get; set; }
        = ((FloatProperty)FindProp(properties, CharacterColumns.Friendship_ShotAttack).Tag!).Value;
    /// <summary>Value of the row's Friendship_Defense column, a defense factor tied to the friendship level.</summary>
    public float Friendship_Defense { get; set; }
        = ((FloatProperty)FindProp(properties, CharacterColumns.Friendship_Defense).Tag!).Value;
    /// <summary>
    /// Value of the row's Friendship_CraftSpeed column, a work speed factor tied to the friendship level.
    /// </summary>
    public float Friendship_CraftSpeed { get; set; }
        = ((FloatProperty)FindProp(properties, CharacterColumns.Friendship_CraftSpeed).Tag!).Value;
    /// <summary>Multiplier on maximum health when the character is an enemy.</summary>
    public float EnemyMaxHPRate { get; set; }
        = ((FloatProperty)FindProp(properties, CharacterColumns.EnemyMaxHPRate).Tag!).Value;
    /// <summary>Multiplier on damage the character takes as an enemy.</summary>
    public float EnemyReceiveDamageRate { get; set; }
        = ((FloatProperty)FindProp(properties, CharacterColumns.EnemyReceiveDamageRate).Tag!).Value;
    /// <summary>Multiplier on damage the character deals as an enemy.</summary>
    public float EnemyInflictDamageRate { get; set; }
        = ((FloatProperty)FindProp(properties, CharacterColumns.EnemyInflictDamageRate).Tag!).Value;
    /// <summary>Multiplier on the cooldown of the character's active skills (Waza) as an enemy.</summary>
    public float EnemyWazaCoolTimeRate { get; set; }
        = ((FloatProperty)FindProp(properties, CharacterColumns.EnemyWazaCoolTimeRate).Tag!).Value;
    /// <summary>Correction factor applied to the capture rate.</summary>
    public float CaptureRateCorrect { get; set; }
        = ((FloatProperty)FindProp(properties, CharacterColumns.CaptureRateCorrect).Tag!).Value;
    /// <summary>Multiplier on the experience the character gives.</summary>
    public float ExpRatio { get; set; } = ((FloatProperty)FindProp(properties, CharacterColumns.ExpRatio).Tag!).Value;
    /// <summary>Trade price of the character.</summary>
    public float Price { get; set; } = ((FloatProperty)FindProp(properties, CharacterColumns.Price).Tag!).Value;
    /// <summary>Rate at which the character's status effect resistance rises.</summary>
    public float StatusResistUpRate { get; set; }
        = ((FloatProperty)FindProp(properties, CharacterColumns.StatusResistUpRate).Tag!).Value;
    /// <summary>Name of the AI response setting. The randomizer treats "Kill_All" as a hostile human.</summary>
    public string? AIResponse { get; set; }
        = NullCheck(((NameProperty)FindProp(properties, CharacterColumns.AIResponse).Tag!).Value);
    /// <summary>
    /// Name of the AI setting for how the character reacts to what it sees; null when the column is None.
    /// </summary>
    public string? AISightResponse { get; set; }
        = NullCheck(((NameProperty)FindProp(properties, CharacterColumns.AISightResponse).Tag!).Value);
    /// <summary>Slow walking speed.</summary>
    public int SlowWalkSpeed { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.SlowWalkSpeed).Tag!).Value;
    /// <summary>Walking speed.</summary>
    public int WalkSpeed { get; set; } = ((IntProperty)FindProp(properties, CharacterColumns.WalkSpeed).Tag!).Value;
    /// <summary>Running speed.</summary>
    public int RunSpeed { get; set; } = ((IntProperty)FindProp(properties, CharacterColumns.RunSpeed).Tag!).Value;
    /// <summary>Sprint speed while ridden.</summary>
    public int RideSprintSpeed { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.RideSprintSpeed).Tag!).Value;
    /// <summary>Movement speed while carrying items.</summary>
    public int TransportSpeed { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.TransportSpeed).Tag!).Value;
    /// <summary>Swimming speed.</summary>
    public int SwimSpeed { get; set; } = ((IntProperty)FindProp(properties, CharacterColumns.SwimSpeed).Tag!).Value;
    /// <summary>Swimming speed while dashing.</summary>
    public int SwimDashSpeed { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.SwimDashSpeed).Tag!).Value;
    /// <summary>Whether the row is a boss variant of the character.</summary>
    public bool IsBoss { get; set; } = ((BoolProperty)FindProp(properties, CharacterColumns.IsBoss).Tag!).Value;
    /// <summary>Whether the character is a tower boss.</summary>
    public bool IsTowerBoss { get; set; }
        = ((BoolProperty)FindProp(properties, CharacterColumns.IsTowerBoss).Tag!).Value;
    /// <summary>Whether the character is a raid boss.</summary>
    public bool IsRaidBoss { get; set; } = ((BoolProperty)FindProp(properties, CharacterColumns.IsRaidBoss).Tag!).Value;
    /// <summary>Whether the boss health bar is shown for the character.</summary>
    public bool UseBossHPGauge { get; set; }
        = ((BoolProperty)FindProp(properties, CharacterColumns.UseBossHPGauge).Tag!).Value;
    /// <summary>Battle music enum value, without the enum type prefix.</summary>
    public string? BattleBgm { get; set; }
        = NullCheck(((EnumProperty)FindProp(properties, CharacterColumns.BattleBgm).Tag!).Value)
            ?.SubstringAfterLast(':');
    /// <summary>Whether the character ignores flinching.</summary>
    public bool IgnoreLeanBack { get; set; }
        = ((BoolProperty)FindProp(properties, CharacterColumns.IgnoreLeanBack).Tag!).Value;
    /// <summary>Whether the character ignores being knocked away.</summary>
    public bool IgnoreBlowAway { get; set; }
        = ((BoolProperty)FindProp(properties, CharacterColumns.IgnoreBlowAway).Tag!).Value;
    /// <summary>Whether the character ignores stuns.</summary>
    public bool IgnoreStun { get; set; } = ((BoolProperty)FindProp(properties, CharacterColumns.IgnoreStun).Tag!).Value;
    /// <summary>Maximum fullness of the character's stomach.</summary>
    public int MaxFullStomach { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.MaxFullStomach).Tag!).Value;
    /// <summary>Rate at which the character's fullness decreases.</summary>
    public float FullStomachDecreaseRate { get; set; }
        = ((FloatProperty)FindProp(properties, CharacterColumns.FullStomachDecreaseRate).Tag!).Value;
    /// <summary>Amount of food the character eats.</summary>
    public int FoodAmount { get; set; } = ((IntProperty)FindProp(properties, CharacterColumns.FoodAmount).Tag!).Value;
    /// <summary>Distance the character can see.</summary>
    public int ViewingDistance { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.ViewingDistance).Tag!).Value;
    /// <summary>Angle of the character's field of view.</summary>
    public int ViewingAngle { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.ViewingAngle).Tag!).Value;
    /// <summary>Factor for how well the character hears.</summary>
    public float HearingRate { get; set; }
        = ((FloatProperty)FindProp(properties, CharacterColumns.HearingRate).Tag!).Value;
    /// <summary>Value of the row's NooseTrap flag.</summary>
    public bool NooseTrap { get; set; } = ((BoolProperty)FindProp(properties, CharacterColumns.NooseTrap).Tag!).Value;
    /// <summary>Whether the character is active at night.</summary>
    public bool Nocturnal { get; set; } = ((BoolProperty)FindProp(properties, CharacterColumns.Nocturnal).Tag!).Value;
    /// <summary>Value of the row's BiologicalGrade column.</summary>
    public int BiologicalGrade { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.BiologicalGrade).Tag!).Value;
    /// <summary>Value of the row's Predator flag.</summary>
    public bool Predator { get; set; } = ((BoolProperty)FindProp(properties, CharacterColumns.Predator).Tag!).Value;
    /// <summary>Value of the row's Edible flag.</summary>
    public bool Edible { get; set; } = ((BoolProperty)FindProp(properties, CharacterColumns.Edible).Tag!).Value;
    /// <summary>Base stamina.</summary>
    public int Stamina { get; set; } = ((IntProperty)FindProp(properties, CharacterColumns.Stamina).Tag!).Value;
    /// <summary>Chance, in percent, that the character is male.</summary>
    public int MaleProbability { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.MaleProbability).Tag!).Value;
    /// <summary>Breeding rank used to work out the child of two parents.</summary>
    public int CombiRank { get; set; } = ((IntProperty)FindProp(properties, CharacterColumns.CombiRank).Tag!).Value;
    /// <summary>Priority among characters that share a breeding rank.</summary>
    public int CombiDuplicatePriority { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.CombiDuplicatePriority).Tag!).Value;
    /// <summary>Whether the character is left out of breeding results.</summary>
    public bool IgnoreCombi { get; set; }
        = ((BoolProperty)FindProp(properties, CharacterColumns.IgnoreCombi).Tag!).Value;
    /// <summary>Half the height of the character's collision capsule.</summary>
    public float MeshCapsuleHalfHeight { get; set; }
        = ((FloatProperty)FindProp(properties, CharacterColumns.MeshCapsuleHalfHeight).Tag!).Value;
    /// <summary>Radius of the character's collision capsule.</summary>
    public float MeshCapsuleRadius { get; set; }
        = ((FloatProperty)FindProp(properties, CharacterColumns.MeshCapsuleRadius).Tag!).Value;
    /// <summary>Enum value of the character's best work type, without the enum type prefix.</summary>
    public string? BestWorkSuitability { get; set; }
        = NullCheck(((EnumProperty)FindProp(properties, CharacterColumns.BestWorkSuitability).Tag!).Value)
            ?.SubstringAfterLast(':');
    /// <summary>Level of the kindling work skill.</summary>
    public int WorkSuitability_EmitFlame { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.WorkSuitability_EmitFlame).Tag!).Value;
    /// <summary>Level of the watering work skill.</summary>
    public int WorkSuitability_Watering { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.WorkSuitability_Watering).Tag!).Value;
    /// <summary>Level of the planting work skill.</summary>
    public int WorkSuitability_Seeding { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.WorkSuitability_Seeding).Tag!).Value;
    /// <summary>Level of the electricity generating work skill.</summary>
    public int WorkSuitability_GenerateElectricity { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.WorkSuitability_GenerateElectricity).Tag!).Value;
    /// <summary>Level of the handiwork work skill.</summary>
    public int WorkSuitability_Handcraft { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.WorkSuitability_Handcraft).Tag!).Value;
    /// <summary>Level of the gathering work skill.</summary>
    public int WorkSuitability_Collection { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.WorkSuitability_Collection).Tag!).Value;
    /// <summary>Level of the lumbering work skill.</summary>
    public int WorkSuitability_Deforest { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.WorkSuitability_Deforest).Tag!).Value;
    /// <summary>Level of the mining work skill.</summary>
    public int WorkSuitability_Mining { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.WorkSuitability_Mining).Tag!).Value;
    /// <summary>Level of the oil extraction work skill.</summary>
    public int WorkSuitability_OilExtraction { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.WorkSuitability_OilExtraction).Tag!).Value;
    /// <summary>Level of the medicine production work skill.</summary>
    public int WorkSuitability_ProductMedicine { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.WorkSuitability_ProductMedicine).Tag!).Value;
    /// <summary>Level of the cooling work skill.</summary>
    public int WorkSuitability_Cool { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.WorkSuitability_Cool).Tag!).Value;
    /// <summary>Level of the transporting work skill.</summary>
    public int WorkSuitability_Transport { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.WorkSuitability_Transport).Tag!).Value;
    /// <summary>Level of the farming work skill.</summary>
    public int WorkSuitability_MonsterFarm { get; set; }
        = ((IntProperty)FindProp(properties, CharacterColumns.WorkSuitability_MonsterFarm).Tag!).Value;
    /// <summary>First passive skill the character always has; null when the column is None.</summary>
    public string? PassiveSkill1 { get; set; }
        = NullCheck(((NameProperty)FindProp(properties, CharacterColumns.PassiveSkill1).Tag!).Value);
    /// <summary>Second passive skill the character always has; null when the column is None.</summary>
    public string? PassiveSkill2 { get; set; }
        = NullCheck(((NameProperty)FindProp(properties, CharacterColumns.PassiveSkill2).Tag!).Value);
    /// <summary>Third passive skill the character always has; null when the column is None.</summary>
    public string? PassiveSkill3 { get; set; }
        = NullCheck(((NameProperty)FindProp(properties, CharacterColumns.PassiveSkill3).Tag!).Value);
    /// <summary>Fourth passive skill the character always has; null when the column is None.</summary>
    public string? PassiveSkill4 { get; set; }
        = NullCheck(((NameProperty)FindProp(properties, CharacterColumns.PassiveSkill4).Tag!).Value);
    /// <summary>ID of the item given the first time the character is defeated; null when the column is None.</summary>
    public string? FirstDefeatRewardItemId { get; set; }
        = NullCheck(((NameProperty)FindProp(properties, CharacterColumns.FirstDefeatRewardItemId).Tag!).Value);
}