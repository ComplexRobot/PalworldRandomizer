namespace PalworldRandomizer.Notifications;

/// <summary>
/// Shows toast notifications and lets the minor ones run out.
/// </summary>
public interface IToasts {
    /// <summary>
    /// Raised for each toast to show.
    /// </summary>
    event EventHandler<ToastMessage>? Shown;

    /// <summary>
    /// Raised for each minor toast when its time is up.
    /// </summary>
    event EventHandler<ToastMessage>? Expired;

    /// <summary>
    /// Shows <paramref name="toast"/>.
    /// </summary>
    void Show(ToastMessage toast);
}