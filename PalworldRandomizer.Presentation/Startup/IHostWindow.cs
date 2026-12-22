using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Presentation.Startup;

/// <summary>
/// The window of a host whose system gives the window no buttons, so that the app draws them. Each member may be called
/// on the app's thread.
/// </summary>
public interface IHostWindow : IMaximizableWindow {
    /// <summary>
    /// Minimizes the window.
    /// </summary>
    void Minimize();

    /// <summary>
    /// Closes the window, which ends the app.
    /// </summary>
    void Close();
}