using System.Diagnostics;
using NUnit.Framework;
using PalworldRandomizer.Core.Notifications;
using PalworldRandomizer.Presentation.ToastDisplay;

namespace ServicesTests;

/// <summary>
/// Tests of presentation's toast list: the notifications it shows, its order and limit, closing a toast and the time a
/// minor toast stays.
/// </summary>
public sealed class ToastsTests {
    /// <summary>
    /// The most toasts on screen at once.
    /// </summary>
    private const int _maxCount = 10;

    /// <summary>
    /// The time a minor toast stays on screen.
    /// </summary>
    private static readonly TimeSpan _minorLifetime = TimeSpan.FromSeconds(5);

    /// <summary>
    /// A notification that the core raises comes on screen as a toast with its title, text and importance.
    /// </summary>
    [Test]
    public void ANotificationBecomesAToast() {
        Notifier notifier = new();
        ToastList toasts = new(notifier);
        notifier.Raise(new("Title", "Text", true));
        Assert.That(toasts.Toasts.Select(toast => (toast.Title, toast.Text, toast.Important)),
            Is.EqualTo((List<(string, string, bool)>)[("Title", "Text", true)]));
    }

    /// <summary>
    /// The list keeps 10 toasts in the order they came, and an eleventh closes the oldest.
    /// </summary>
    [Test]
    public void AnEleventhToastClosesTheOldest() {
        ToastList toasts = new(new Notifier());
        List<Toast> shown =
            [.. Enumerable.Range(1, _maxCount + 1).Select(number => new Toast($"Toast {number}", "Text", true))];
        shown.Take(_maxCount).ToList().ForEach(toasts.Show);
        Assert.That(toasts.Toasts, Is.EqualTo(shown.Take(_maxCount)));
        toasts.Show(shown[^1]);
        Assert.That(toasts.Toasts, Is.EqualTo(shown.Skip(1)));
    }

    /// <summary>
    /// Closing a toast takes only that toast off the screen, also when another has the same values, and announces the
    /// change once.
    /// </summary>
    [Test]
    public void ClosingAToastTakesOnlyThatOne() {
        ToastList toasts = new(new Notifier());
        Toast first = new("Saved", "done", true);
        Toast second = new("Saved", "done", true);
        Toast third = new("Other", "text", true);
        toasts.Show(first);
        toasts.Show(second);
        toasts.Show(third);
        int changes = 0;
        toasts.Changed += (_, _) => changes++;
        toasts.Close(second);
        Assert.That(toasts.Toasts, Is.EqualTo((List<Toast>)[first, third]));
        Assert.That(changes, Is.EqualTo(1));
    }

    /// <summary>
    /// A minor toast closes after 5 seconds, and an important one shown before it stays.
    /// </summary>
    [Test]
    public async Task OnlyTheMinorToastCloses() {
        ToastList toasts = new(new Notifier());
        Toast important = new("Important", "stays", true);
        Toast minor = new("Minor", "goes", false);
        TaskCompletionSource<TimeSpan> minorClosed = new();
        var sinceShow = Stopwatch.StartNew();
        toasts.Show(important);
        toasts.Show(minor);
        toasts.Changed += (_, _) => minorClosed.TrySetResult(sinceShow.Elapsed);
        Assert.That(toasts.Toasts, Is.EqualTo((List<Toast>)[important, minor]));
        TimeSpan closedAfter = await minorClosed.Task.WaitAsync(TimeSpan.FromSeconds(30));
        Assert.That(closedAfter, Is.GreaterThanOrEqualTo(_minorLifetime * 0.9));
        Assert.That(toasts.Toasts, Is.EqualTo((List<Toast>)[important]));
    }
}