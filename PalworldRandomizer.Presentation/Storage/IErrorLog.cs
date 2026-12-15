namespace PalworldRandomizer.Presentation.Storage;

/// <summary>
/// The error log of the app, which a UI hands in: a file on desktop, the browser's storage in the browser.
/// </summary>
public interface IErrorLog {
    /// <summary>
    /// Appends <paramref name="entry"/>, one finished entry, to the end of the log.
    /// </summary>
    void Append(string entry);
}