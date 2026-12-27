namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Thrown by <see cref="IGameFileLoader.Open"/> when the archive or the mapping file did not pass. It holds the
/// state of each file, the game version and the failure of each file as its inner exception.
/// </summary>
/// <param name="archive">The state of the archive.</param>
/// <param name="mappings">The state of the mapping file.</param>
/// <param name="gameVersion">The game version that the archive gave, or null.</param>
/// <param name="inner">The failure that a check met, or those of both files in one.</param>
public sealed class GameFileException(GameFileState archive, GameFileState mappings, string? gameVersion,
    Exception inner) : Exception($"The archive is {archive} and the mapping file is {mappings}.", inner) {
    /// <summary>The state of the archive.</summary>
    public GameFileState Archive { get; } = archive;

    /// <summary>The state of the mapping file.</summary>
    public GameFileState Mappings { get; } = mappings;

    /// <summary>The game version in the archive, or null when the archive gave none.</summary>
    public string? GameVersion { get; } = gameVersion;
}