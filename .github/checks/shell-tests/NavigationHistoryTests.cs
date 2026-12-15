using NUnit.Framework;
using PalworldRandomizer.Presentation.ViewModels;

namespace ShellTests;

/// <summary>
/// Plain tests of a page's navigation history.
/// </summary>
public sealed class NavigationHistoryTests {
    /// <summary>
    /// The first entry of each history in these tests.
    /// </summary>
    private readonly HistoryEntry first = new("First");

    /// <summary>
    /// The second entry of each history in these tests.
    /// </summary>
    private readonly HistoryEntry second = new("Second");

    /// <summary>
    /// The third entry of each history in these tests.
    /// </summary>
    private readonly HistoryEntry third = new("Third");

    /// <summary>
    /// A history of the three entries whose last one is current.
    /// </summary>
    private NavigationHistory ThreeEntries() {
        NavigationHistory history = new(first);
        history.Add(second);
        history.Add(third);
        return history;
    }

    /// <summary>
    /// A new history holds one entry, which is current, and has no way back or forward.
    /// </summary>
    [Test]
    public void StartsWithOneEntry() {
        NavigationHistory history = new(first);
        Assert.That(history.Current, Is.SameAs(first));
        Assert.That(history.HasMoreThanOneEntry, Is.False);
        Assert.That(history.CanGoBack, Is.False);
        Assert.That(history.CanGoForward, Is.False);
        Assert.That(history.GoBackCommand.CanExecute(null), Is.False);
    }

    /// <summary>
    /// An added entry becomes current, and the history then holds more than one entry.
    /// </summary>
    [Test]
    public void AddedEntryBecomesCurrent() {
        NavigationHistory history = new(first);
        List<string?> changes = [];
        history.PropertyChanged += (_, change) => changes.Add(change.PropertyName);
        history.Add(second);
        Assert.That(history.Current, Is.SameAs(second));
        Assert.That(history.HasMoreThanOneEntry, Is.True);
        Assert.That(changes, Does.Contain(nameof(NavigationHistory.HasMoreThanOneEntry)));
    }

    /// <summary>
    /// Back and forward move one entry each way and list the entries each way, nearest first.
    /// </summary>
    [Test]
    public void GoesBackAndForward() {
        NavigationHistory history = ThreeEntries();
        Assert.That(history.EntriesBehind, Is.EqualTo((HistoryEntry[])[second, first]));
        history.GoBackCommand.Execute(null);
        Assert.That(history.Current, Is.SameAs(second));
        Assert.That(history.EntriesBehind, Is.EqualTo((HistoryEntry[])[first]));
        Assert.That(history.EntriesAhead, Is.EqualTo((HistoryEntry[])[third]));
        history.GoBackCommand.Execute(null);
        Assert.That(history.Current, Is.SameAs(first));
        Assert.That(history.CanGoBack, Is.False);
        Assert.That(history.EntriesAhead, Is.EqualTo((HistoryEntry[])[second, third]));
        history.GoForwardCommand.Execute(null);
        Assert.That(history.Current, Is.SameAs(second));
        Assert.That(history.CanGoForward, Is.True);
    }

    /// <summary>
    /// Back with no entry behind and forward with no entry ahead leave the current entry as it is.
    /// </summary>
    [Test]
    public void BackAndForwardStopAtTheEnds() {
        NavigationHistory history = ThreeEntries();
        history.GoForwardCommand.Execute(null);
        Assert.That(history.Current, Is.SameAs(third));
        history.GoToCommand.Execute(first);
        history.GoBackCommand.Execute(null);
        Assert.That(history.Current, Is.SameAs(first));
    }

    /// <summary>
    /// Going to a chosen entry makes it current, either way.
    /// </summary>
    [Test]
    public void GoesToAChosenEntry() {
        NavigationHistory history = ThreeEntries();
        history.GoToCommand.Execute(first);
        Assert.That(history.Current, Is.SameAs(first));
        history.GoToCommand.Execute(third);
        Assert.That(history.Current, Is.SameAs(third));
    }

    /// <summary>
    /// An entry added after going back drops the entries that were ahead.
    /// </summary>
    [Test]
    public void AddingAfterGoingBackDropsTheEntriesAhead() {
        NavigationHistory history = ThreeEntries();
        HistoryEntry other = new("Other");
        history.GoToCommand.Execute(first);
        history.Add(other);
        Assert.That(history.Current, Is.SameAs(other));
        Assert.That(history.EntriesBehind, Is.EqualTo((HistoryEntry[])[first]));
        Assert.That(history.EntriesAhead, Is.Empty);
        Assert.That(history.CanGoForward, Is.False);
    }

    /// <summary>
    /// Going to an entry that the history has dropped leaves the current entry as it is.
    /// </summary>
    [Test]
    public void GoingToADroppedEntryDoesNothing() {
        NavigationHistory history = ThreeEntries();
        HistoryEntry other = new("Other");
        history.GoToCommand.Execute(first);
        history.Add(other);
        Assert.That(() => history.GoToCommand.Execute(third), Throws.Nothing);
        Assert.That(history.Current, Is.SameAs(other));
    }
}