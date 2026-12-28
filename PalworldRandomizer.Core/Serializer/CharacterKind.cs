namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// The kinds of bosses for which the game has a word of its own beside that for an alpha. The page knows them by these
/// names.
/// </summary>
public enum CharacterKind {
    /// <summary>A Pal that hunts the player at night.</summary>
    Predator,
    /// <summary>A human that the game shows as a wanted fugitive.</summary>
    HumanBoss,
    /// <summary>A boss of a tower.</summary>
    TowerBoss,
}