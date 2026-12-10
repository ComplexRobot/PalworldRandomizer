namespace PalworldRandomizer.Notifications;

/// <summary>
/// Announces each toast, and announces a minor one again when <paramref name="minorLifetime"/> has passed.
/// </summary>
public sealed class Toasts(TimeSpan minorLifetime) : IToasts {
    /// <inheritdoc/>
    public event EventHandler<ToastMessage>? Shown;

    /// <inheritdoc/>
    public event EventHandler<ToastMessage>? Expired;

    /// <inheritdoc/>
    public void Show(ToastMessage toast) {
        Shown?.Invoke(this, toast);

        if (!toast.Important) {
            _ = Expire(toast);
        }
    }

    /// <summary>
    /// Raises <see cref="Expired"/> for <paramref name="toast"/> after the lifetime of a minor toast.
    /// </summary>
    private async Task Expire(ToastMessage toast) {
        await Task.Delay(minorLifetime);
        Expired?.Invoke(this, toast);
    }
}