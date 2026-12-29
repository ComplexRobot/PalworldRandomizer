namespace PalworldRandomizer.Core.PalworldDefinitions;

/// <summary>
/// The kinds of work suitability that the game had when this app was made. The app takes the kinds from the game files,
/// and this list only tells a loss, which goes to the error log, from what a new kind never had.
/// </summary>
public static class KnownWorkKinds {
    /// <summary>The names of the kinds, each of which ends the name of the column with its levels.</summary>
    public static IReadOnlyList<string> All { get; } = Array.AsReadOnly<string>([
        "EmitFlame", "Watering", "Seeding", "GenerateElectricity", "Handcraft", "Collection", "Deforest", "Mining",
        "OilExtraction", "ProductMedicine", "Cool", "Transport", "MonsterFarm",
    ]);
}