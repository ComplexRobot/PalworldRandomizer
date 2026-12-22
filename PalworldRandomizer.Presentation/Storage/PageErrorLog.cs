using PalworldRandomizer.Presentation.Wire;

namespace PalworldRandomizer.Presentation.Storage;

/// <summary>
/// Logs the errors that the page of the app met, which it hands its host as texts.
/// </summary>
/// <param name="log">The error log of the app.</param>
public sealed class PageErrorLog(IErrorLog log) {
    /// <summary>
    /// Logs the error with <paramref name="text"/> at the present time.
    /// </summary>
    public void Report(string text) =>
        log.Append(ErrorLogEntry.Of(new RendererException(text), TimeProvider.System.GetUtcNow()));
}