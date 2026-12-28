namespace PalworldRandomizer.Core.Randomizer.PalSpawn;

/// <summary>
/// The kind of a pal spawner in the game files.
/// </summary>
public enum SpawnerKind {
    /// <summary>No pal spawner, but a cage or an egg.</summary>
    None,
    /// <summary>An overworld spawner without a boss.</summary>
    Field,
    /// <summary>A dungeon spawner without a boss.</summary>
    Dungeon,
    /// <summary>An overworld spawner of a boss.</summary>
    FieldBoss,
    /// <summary>A dungeon spawner of a boss.</summary>
    DungeonBoss,
}