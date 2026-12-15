using System.Globalization;
using PalworldRandomizer.Localization;

namespace PalworldRandomizer.Notifications;

/// <summary>
/// Reports each error that the app did not handle and each settings file that could not be read as an important
/// toast in the language of <paramref name="texts"/>. An error is also marked as reported and written to the error
/// log.
/// </summary>
/// <param name="texts">The interface texts that the toasts take their titles and texts from.</param>
/// <param name="toasts">The toasts that the reports show.</param>
/// <param name="log">Appends an exception to the error log.</param>
public sealed class ErrorReporter(ITexts texts, IToasts toasts, Action<Exception> log) : IErrorReporter {
    /// <summary>
    /// The key in an exception's data that marks it as reported.
    /// </summary>
    private const string ReportedKey = "PalworldRandomizer.Reported";

    /// <summary>
    /// The key of the title of the toast for an error.
    /// </summary>
    private const string UnhandledErrorTitleKey = "UnhandledErrorTitle";

    /// <summary>
    /// The key of the title of the toast for a settings file that could not be read.
    /// </summary>
    private const string UnreadableSettingsTitleKey = "UnreadableSettingsTitle";

    /// <summary>
    /// The key of the text of the toast for a settings file that could not be read, with the file's name as its one
    /// format item.
    /// </summary>
    private const string UnreadableSettingsTextKey = "UnreadableSettingsText";

    /// <inheritdoc/>
    public void Report(Exception exception) {
        exception.Data[ReportedKey] = true;
        log(exception);
        toasts.Show(new(texts[UnhandledErrorTitleKey], exception.Message, true));
    }

    /// <inheritdoc/>
    public void ReportUnobserved(AggregateException error) => error.InnerExceptions
        .Where(exception => !exception.Data.Contains(ReportedKey)).ToList()
        .ForEach(Report);

    /// <inheritdoc/>
    public void ReportUnreadableSettings(string name) => toasts.Show(new(texts[UnreadableSettingsTitleKey],
        string.Format(CultureInfo.CurrentCulture, texts[UnreadableSettingsTextKey], name), true));
}