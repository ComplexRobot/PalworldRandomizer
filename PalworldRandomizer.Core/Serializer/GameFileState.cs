namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// What opening the game files found out about one of the two files.
/// </summary>
public enum GameFileState {
    /// <summary>The file passed every check.</summary>
    Passed,
    /// <summary>The system did not open the file, or stopped giving its bytes.</summary>
    Unopened,
    /// <summary>The file could not be read as a file of its kind.</summary>
    Unreadable,
    /// <summary>The mapping file was read, but the character tables cannot be read with it.</summary>
    OutOfDate,
    /// <summary>The mapping file was read, but could not be checked because the archive did not pass.</summary>
    NotTested,
}