using PalworldRandomizer.Presentation.Storage;

namespace PalworldRandomizer.Presentation.Startup;

/// <summary>
/// Starts the app below the UI on the settings storage and the error log that a UI hands in.
/// </summary>
public interface IAppStart {
    /// <summary>
    /// Builds the core's services and the shell on <paramref name="settingsStorage"/> and <paramref name="errorLog"/>,
    /// and returns the parts that a UI shows and reports to.
    /// </summary>
    StartedApp Start(ISettingsStorage settingsStorage, IErrorLog errorLog);
}