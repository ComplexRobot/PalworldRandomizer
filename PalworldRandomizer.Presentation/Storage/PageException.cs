namespace PalworldRandomizer.Presentation.Storage;

/// <summary>
/// An error that the page of the app met and reported with its text.
/// </summary>
/// <param name="message">The text of the error that the page reported.</param>
internal sealed class PageException(string message) : Exception(message);