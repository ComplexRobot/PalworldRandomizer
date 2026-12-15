namespace PalworldRandomizer.Core.Notifications;

/// <summary>
/// Hands each notification to the subscribers of <see cref="Raised"/> as it comes.
/// </summary>
public sealed class Notifier : INotifier {
    /// <inheritdoc/>
    public event EventHandler<Notification>? Raised;

    /// <inheritdoc/>
    public void Raise(Notification notification) => Raised?.Invoke(this, notification);
}