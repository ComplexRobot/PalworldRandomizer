using System.Collections.Immutable;
using PalworldRandomizer.Core.Notifications;

namespace PalworldRandomizer.Presentation.ToastDisplay;

/// <summary>
/// The toasts on screen, at most <see cref="MaxCount"/>. It shows each notification of the core as a toast, closes the
/// oldest toast to make room for one more, and closes a minor toast once <see cref="MinorLifetime"/> has passed. Any
/// thread may change it, and <see cref="Changed"/> is raised on the thread that changed it.
/// </summary>
public sealed class ToastList : IToastList {
    /// <summary>
    /// The most toasts on screen at once.
    /// </summary>
    private const int MaxCount = 10;

    /// <summary>
    /// The time a minor toast stays on screen.
    /// </summary>
    private static readonly TimeSpan MinorLifetime = TimeSpan.FromSeconds(5);

    /// <summary>
    /// Keeps two threads from changing <see cref="toasts"/> at once.
    /// </summary>
    private readonly Lock toastsLock = new();

    /// <summary>
    /// The toasts on screen, oldest first.
    /// </summary>
    private ImmutableList<Toast> toasts = [];

    /// <summary>
    /// Shows each notification that <paramref name="notifier"/> raises as a toast.
    /// </summary>
    public ToastList(INotifier notifier) => notifier.Raised += (_, notification) =>
        Show(new(notification.Title, notification.Text, notification.Important));

    /// <inheritdoc/>
    public event EventHandler? Changed;

    /// <inheritdoc/>
    public IReadOnlyList<Toast> Toasts => toasts;

    /// <inheritdoc/>
    public void Show(Toast toast) {
        lock (toastsLock) {
            toasts = (toasts.Count == MaxCount ? toasts.RemoveAt(0) : toasts).Add(toast);
        }

        Changed?.Invoke(this, EventArgs.Empty);

        if (!toast.Important) {
            _ = CloseLater(toast);
        }
    }

    /// <inheritdoc/>
    public void Close(Toast toast) {
        bool closed;

        lock (toastsLock) {
            closed = toasts.Contains(toast);
            toasts = toasts.Remove(toast);
        }

        if (closed) {
            Changed?.Invoke(this, EventArgs.Empty);
        }
    }

    /// <summary>
    /// Closes <paramref name="toast"/> once <see cref="MinorLifetime"/> has passed, unless it is closed already.
    /// </summary>
    private async Task CloseLater(Toast toast) {
        await Task.Delay(MinorLifetime);
        Close(toast);
    }
}