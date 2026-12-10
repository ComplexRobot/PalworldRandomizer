using System.Diagnostics;
using NUnit.Framework;
using PalworldRandomizer.Notifications;

namespace ServicesTests;

/// <summary>
/// Tests of the toast timing and of which toasts count as equal.
/// </summary>
public sealed class ToastsTests {
    /// <summary>
    /// A minor toast expires after its lifetime, and an important one shown before it does not.
    /// </summary>
    [Test]
    public async Task OnlyTheMinorToastExpires() {
        var lifetime = TimeSpan.FromSeconds(1);
        Toasts toasts = new(lifetime);
        List<ToastMessage> shown = [];
        List<ToastMessage> expired = [];
        TaskCompletionSource<TimeSpan> minorExpired = new();
        Stopwatch sinceShow = new();
        toasts.Shown += (_, toast) => shown.Add(toast);
        toasts.Expired += (_, toast) => {
            expired.Add(toast);
            minorExpired.SetResult(sinceShow.Elapsed);
        };
        ToastMessage important = new("Important", "stays", true);
        ToastMessage minor = new("Minor", "goes", false);
        toasts.Show(important);
        sinceShow.Start();
        toasts.Show(minor);
        Assert.That(shown, Is.EqualTo((List<ToastMessage>)[important, minor]));
        Assert.That(expired, Is.Empty);
        TimeSpan expiredAfter = await minorExpired.Task.WaitAsync(TimeSpan.FromSeconds(30));
        Assert.That(expiredAfter, Is.GreaterThanOrEqualTo(lifetime * 0.75));
        await Task.Delay(TimeSpan.FromMilliseconds(200));
        Assert.That(expired, Is.EqualTo((List<ToastMessage>)[minor]));
    }

    /// <summary>
    /// Two toasts made with the same values are not equal, so closing one leaves the other open.
    /// </summary>
    [Test]
    public void ToastsWithEqualValuesAreNotEqual() {
        ToastMessage first = new("Saved", "done", false);
        ToastMessage second = new("Saved", "done", false);
        Assert.That(second, Is.Not.EqualTo(first));
    }
}