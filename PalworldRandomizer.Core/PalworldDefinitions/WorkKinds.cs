namespace PalworldRandomizer.Core.PalworldDefinitions;

/// <summary>
/// The kinds of work suitability of the game.
/// </summary>
public static class WorkKinds {
    /// <summary>
    /// The name of every kind, in the order of the columns with their levels. It ends the name of such a column and
    /// that of the row with its word.
    /// </summary>
    public static IReadOnlyList<string> All { get; } = Array.AsReadOnly<string>([
        "EmitFlame", "Watering", "Seeding", "GenerateElectricity", "Handcraft", "Collection", "Deforest", "Mining",
        "OilExtraction", "ProductMedicine", "Cool", "Transport", "MonsterFarm",
    ]);
}