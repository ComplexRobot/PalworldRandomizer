using NeoAstra;

namespace PalworldRandomizer.NeoHost.Splash;

/// <summary>
/// The splash, a picture that the host draws into the window itself before the web view starts.
/// </summary>
internal interface ISplash {
    /// <summary>
    /// Puts the picture into <paramref name="window"/>, which is still hidden.
    /// </summary>
    void Draw(NeoWindow window);

    /// <summary>
    /// Ends once the shown window has drawn the picture.
    /// </summary>
    Task WaitUntilShown();

    /// <summary>
    /// The place of the web view in <paramref name="window"/>.
    /// </summary>
    NeoAstraHost Host(NeoWindow window) => NeoAstraHost.FillWindow(window);

    /// <summary>
    /// Puts the picture above the web view, which has just opened.
    /// </summary>
    void Raise();

    /// <summary>
    /// Lets the web view draw below the picture, once its page runs.
    /// </summary>
    void ShowView() {
    }

    /// <summary>
    /// Takes the picture out of the window.
    /// </summary>
    void Remove();
}
