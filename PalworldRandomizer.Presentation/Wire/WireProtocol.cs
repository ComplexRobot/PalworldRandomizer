namespace PalworldRandomizer.Presentation.Wire;

/// <summary>
/// The version of the messages between presentation and a renderer, which each message carries. Each side rejects a
/// message of another version, because the other side was then built with other message types.
/// </summary>
internal static class WireProtocol {
    /// <summary>
    /// The version of the messages that this build writes and reads.
    /// </summary>
    public const int Version = 1;
}