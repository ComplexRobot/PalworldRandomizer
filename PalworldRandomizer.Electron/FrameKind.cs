namespace PalworldRandomizer.Electron;

/// <summary>
/// The kind of a frame between the Electron host's main process and the app's .NET process.
/// </summary>
internal enum FrameKind {
    /// <summary>
    /// A report message of the renderer, from the host to the app.
    /// </summary>
    Report,

    /// <summary>
    /// A query message of the renderer, from the host to the app, which waits for its answer.
    /// </summary>
    Ask,

    /// <summary>
    /// The text of an error that the renderer met, from the host to the app.
    /// </summary>
    Fail,

    /// <summary>
    /// An update message, from the app to the host.
    /// </summary>
    Update,

    /// <summary>
    /// The decision on the last query, from the app to the host.
    /// </summary>
    Answer,
}
