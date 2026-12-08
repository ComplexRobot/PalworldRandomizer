namespace PalworldRandomizer.Randomizer;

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