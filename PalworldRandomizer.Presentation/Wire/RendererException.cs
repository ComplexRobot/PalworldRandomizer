namespace PalworldRandomizer.Presentation.Wire;

/// <summary>
/// An error that a renderer met and reported with its text, such as an update that failed a check.
/// </summary>
/// <param name="message">The text of the error that the renderer reported.</param>
internal sealed class RendererException(string message) : Exception(message);