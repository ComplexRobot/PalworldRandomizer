using NUnit.Framework;
using PalworldRandomizer.Notifications;

namespace ServicesTests;

/// <summary>
/// Tests of the toast timing.
/// </summary>
public sealed class ToastsTests {
    /// <summary>
    /// A minor toast expires after its lifetime, and an important one shown before it does not.
    /// </summary>
    [Test]
    public async Task OnlyTheMinorToastExpires() {
        Toasts toasts = new(TimeSpan.FromSeconds(1));
        List<ToastMessage> shown = [];
        List<ToastMessage> expired = [];
        TaskCompletionSource minorExpired = new();
        toasts.Shown += (_, toast) => shown.Add(toast);
        toasts.Expired += (_, toast) => {
            expired.Add(toast);
            minorExpired.SetResult();
        };
        ToastMessage important = new("Important", "stays", true);
        ToastMessage minor = new("Minor", "goes", false);
        toasts.Show(important);
        toasts.Show(minor);
        Assert.That(shown, Is.EqualTo((List<ToastMessage>)[important, minor]));
        Assert.That(expired, Is.Empty);
        await minorExpired.Task.WaitAsync(TimeSpan.FromSeconds(30));
        await Task.Delay(TimeSpan.FromMilliseconds(200));
        Assert.That(expired, Is.EqualTo((List<ToastMessage>)[minor]));
    }
}