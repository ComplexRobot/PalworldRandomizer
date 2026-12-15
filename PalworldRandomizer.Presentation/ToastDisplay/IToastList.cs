namespace PalworldRandomizer.Presentation.ToastDisplay;

/// <summary>
/// The toasts on screen, in the order they came. A UI draws them top right over the page.
/// </summary>
public interface IToastList {
    /// <summary>
    /// Raised when a toast comes or goes.
    /// </summary>
    event EventHandler? Changed;

    /// <summary>
    /// The toasts on screen, oldest first.
    /// </summary>
    IReadOnlyList<Toast> Toasts { get; }

    /// <summary>
    /// Puts <paramref name="toast"/> on screen.
    /// </summary>
    void Show(Toast toast);

    /// <summary>
    /// Takes <paramref name="toast"/> off the screen.
    /// </summary>
    void Close(Toast toast);
}