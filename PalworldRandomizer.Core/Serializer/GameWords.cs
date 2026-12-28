using PalworldRandomizer.Core.PalworldDefinitions;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// The words of the game that the page shows, in one language. A word is null when the game has none, neither in that
/// language nor in English.
/// </summary>
/// <param name="Alpha">The word for a boss form, as in Alpha Pal.</param>
/// <param name="Predator">The word for a predator, as in Rampaging.</param>
/// <param name="HumanBoss">The word for a human boss.</param>
/// <param name="TowerBoss">The word for a tower, which also stands for its boss.</param>
/// <param name="Element">The heading of the element types.</param>
/// <param name="WorkSuitability">The heading of the kinds of work suitability.</param>
/// <param name="Level">The heading of the level.</param>
/// <param name="PalpediaNumber">The heading of the number in the Palpedia.</param>
/// <param name="Elements">The word for each of <see cref="ElementType.All"/>, in their order.</param>
/// <param name="WorkKinds">
/// The word for each of <see cref="PalworldDefinitions.WorkKinds.All"/>, in their order.
/// </param>
public sealed record GameWords(string? Alpha, string? Predator, string? HumanBoss, string? TowerBoss, string? Element,
    string? WorkSuitability, string? Level, string? PalpediaNumber, IReadOnlyList<string?> Elements,
    IReadOnlyList<string?> WorkKinds);