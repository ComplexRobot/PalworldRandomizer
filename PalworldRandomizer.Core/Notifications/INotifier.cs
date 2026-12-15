namespace PalworldRandomizer.Core.Notifications;

/// <summary>
/// Raises the app's notifications and keeps none of them.
/// </summary>
public interface INotifier {
    /// <summary>
    /// Raised for each notification.
    /// </summary>
    event EventHandler<Notification>? Raised;

    /// <summary>
    /// Raises <paramref name="notification"/>.
    /// </summary>
    void Raise(Notification notification);
}