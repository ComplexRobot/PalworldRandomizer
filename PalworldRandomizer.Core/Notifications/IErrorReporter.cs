namespace PalworldRandomizer.Core.Notifications;

/// <summary>
/// Reports the errors that the app did not handle and the settings files that could not be read.
/// </summary>
public interface IErrorReporter {
    /// <summary>
    /// Marks <paramref name="exception"/> as reported, writes it to the error log and raises its message as an
    /// important notification.
    /// </summary>
    void Report(Exception exception);

    /// <summary>
    /// Reports each exception inside <paramref name="error"/> that is not marked as reported yet, as
    /// <see cref="Report"/> does.
    /// </summary>
    void ReportUnobserved(AggregateException error);

    /// <summary>
    /// Raises an important notification that says the settings file <paramref name="name"/> could not be read and
    /// that its settings start with their default values.
    /// </summary>
    void ReportUnreadableSettings(string name);
}