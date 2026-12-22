using PalworldRandomizer.Presentation.Storage;

namespace PalworldRandomizer.Presentation.Startup;

/// <summary>
/// Starts the app below the UI on the settings storage and the error log that a UI hands in.
/// </summary>
public interface IAppStart {
    /// <summary>
    /// Builds the core's services and the shell on <paramref name="settingsStorage"/> and <paramref name="errorLog"/>,
    /// and returns the parts that a UI shows and reports to. The window's tree holds buttons for
    /// <paramref name="hostWindow"/> when the host hands one in, and a double-click on empty strip space maximizes it.
    /// </summary>
    StartedApp Start(ISettingsStorage settingsStorage, IErrorLog errorLog, IHostWindow? hostWindow = null);
}