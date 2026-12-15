using PalworldRandomizer.Core.Notifications;

namespace PalworldRandomizer.Presentation.Errors;

/// <summary>
/// Hands each exception that a UI does not handle on to the core's error reporter.
/// </summary>
/// <param name="reporter">The core's error reporter.</param>
internal sealed class ErrorReport(IErrorReporter reporter) : IErrorReport {
    /// <inheritdoc/>
    public void Report(Exception exception) => reporter.Report(exception);
}