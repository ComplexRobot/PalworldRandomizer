using System.Globalization;
using PalworldRandomizer.Core.Localization;

namespace PalworldRandomizer.Core.Notifications;

/// <summary>
/// Reports each error that the app did not handle and each settings file that could not be read as an important
/// notification in the language of <paramref name="texts"/>. An error is also marked as reported and written to the
/// error log.
/// </summary>
/// <param name="texts">The interface texts that the notifications take their titles and texts from.</param>
/// <param name="notifier">The notifier that raises the reports.</param>
/// <param name="log">Appends an exception to the error log.</param>
public sealed class ErrorReporter(ITexts texts, INotifier notifier, Action<Exception> log) : IErrorReporter {
    /// <summary>
    /// The key in an exception's data that marks it as reported.
    /// </summary>
    private const string _reportedKey = "PalworldRandomizer.Reported";

    /// <summary>
    /// The key of the title of the notification for an error.
    /// </summary>
    private const string _unhandledErrorTitleKey = "UnhandledErrorTitle";

    /// <summary>
    /// The key of the title of the notification for a settings file that could not be read.
    /// </summary>
    private const string _unreadableSettingsTitleKey = "UnreadableSettingsTitle";

    /// <summary>
    /// The key of the text of the notification for a settings file that could not be read, with the file's name as its
    /// one format item.
    /// </summary>
    private const string _unreadableSettingsTextKey = "UnreadableSettingsText";

    /// <inheritdoc/>
    public void Report(Exception exception) {
        exception.Data[_reportedKey] = true;
        log(exception);
        notifier.Raise(new(texts[_unhandledErrorTitleKey], exception.Message, true));
    }

    /// <inheritdoc/>
    public void ReportUnobserved(AggregateException error) => error.InnerExceptions
        .Where(exception => !exception.Data.Contains(_reportedKey)).ToList()
        .ForEach(Report);

    /// <inheritdoc/>
    public void ReportUnreadableSettings(string name) => notifier.Raise(new(texts[_unreadableSettingsTitleKey],
        string.Format(CultureInfo.CurrentCulture, texts[_unreadableSettingsTextKey], name), true));
}