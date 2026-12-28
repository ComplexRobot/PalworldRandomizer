namespace PalworldRandomizer.Core.PalworldDefinitions;

/// <summary>
/// The names of the rows with the words that the app takes from the game. All but <see cref="Predator"/> are rows of
/// <see cref="AssetPaths.WordTable"/>.
/// </summary>
public static class WordRows {
    /// <summary>The start of the name of each row with the word for an element type.</summary>
    private const string _elementStart = "COMMON_ELEMENT_NAME_";
    /// <summary>The start of the name of each row with the word for a kind of work suitability.</summary>
    private const string _workStart = "COMMON_WORK_SUITABILITY_";
    /// <summary>The row with the word for a boss form, as in Alpha Pal.</summary>
    public const string Alpha = "PAL_BOX_SORTTYPE_BOSS_FLAG";
    /// <summary>
    /// The row of <see cref="AssetPaths.NamePrefixTextTable"/> with the word before the name of a predator.
    /// </summary>
    public const string Predator = "PREDATOR_NAME";
    /// <summary>The row with the word for a human boss.</summary>
    public const string HumanBoss = "MAP_FILTER_HUMANBOSS";
    /// <summary>The row with the word for a tower.</summary>
    public const string TowerBoss = "MAP_FILTER_BOSSTOWER";
    /// <summary>The row with the heading of the element types.</summary>
    public const string Element = "PAL_BOX_SORTTYPE_ELEMENT_TYPE";
    /// <summary>The row with the heading of the kinds of work suitability.</summary>
    public const string WorkSuitability = "COMMON_WORK_SUITABILITY";
    /// <summary>The row with the heading of the level.</summary>
    public const string Level = "PAL_BOX_SORTTYPE_LEVEL_DESC";
    /// <summary>The row with the heading of the number in the Palpedia.</summary>
    public const string PalpediaNumber = "PAL_BOX_SORTTYPE_PALDEX_INDEX_ASC";

    /// <summary>
    /// The name of the row with the word for the element type with that <paramref name="name"/>.
    /// </summary>
    public static string ElementRow(string name) => $"{_elementStart}{name}";

    /// <summary>
    /// The name of the row with the word for the kind of work suitability with that <paramref name="name"/>.
    /// </summary>
    public static string WorkRow(string name) => $"{_workStart}{name}";
}