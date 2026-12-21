namespace PalworldRandomizer.Electron;

/// <summary>
/// One line of the standard input or output of the app's .NET process: the kind of the frame and the text it carries.
/// </summary>
/// <param name="Kind">The kind of the frame.</param>
/// <param name="Text">The message or the error text that the frame carries.</param>
internal sealed record Frame(FrameKind Kind, string Text);
