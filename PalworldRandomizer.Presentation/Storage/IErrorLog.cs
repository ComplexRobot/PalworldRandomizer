using PalworldRandomizer.Presentation.Wire;

namespace PalworldRandomizer.Presentation.Storage;

/// <summary>
/// The error log of the browser app, in the browser's storage. The host of the desktop app keeps its own.
/// </summary>
public interface IErrorLog {
    /// <summary>
    /// Appends <paramref name="entry"/>, one finished entry, to the end of the log.
    /// </summary>
    void Append(string entry);

    /// <summary>
    /// Appends an entry of the error with <paramref name="text"/>, which the page of the app met, at the present time.
    /// </summary>
    void AppendPageError(string text) =>
        Append(ErrorLogEntry.Of(new RendererException(text), TimeProvider.System.GetUtcNow()));
}