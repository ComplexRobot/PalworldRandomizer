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
    private readonly HistoryEntry _first = new("First");

    /// <summary>
    /// The second entry of each history in these tests.
    /// </summary>
    private readonly HistoryEntry _second = new("Second");

    /// <summary>
    /// The third entry of each history in these tests.
    /// </summary>
    private readonly HistoryEntry _third = new("Third");

    /// <summary>
    /// A history of the three entries whose last one is current.
    /// </summary>
    private NavigationHistory ThreeEntries() {
        NavigationHistory history = new(_first);
        history.Add(_second);
        history.Add(_third);
        return history;
    }

    /// <summary>
    /// A new history holds one entry, which is current, and has no way back or forward.
    /// </summary>
    [Test]
    public void StartsWithOneEntry() {
        NavigationHistory history = new(_first);
        Assert.That(history.Current, Is.SameAs(_first));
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
        NavigationHistory history = new(_first);
        List<string?> changes = [];
        history.PropertyChanged += (_, change) => changes.Add(change.PropertyName);
        history.Add(_second);
        Assert.That(history.Current, Is.SameAs(_second));
        Assert.That(history.HasMoreThanOneEntry, Is.True);
        Assert.That(changes, Does.Contain(nameof(NavigationHistory.HasMoreThanOneEntry)));
    }

    /// <summary>
    /// Back and forward move one entry each way and list the entries each way, nearest first.
    /// </summary>
    [Test]
    public void GoesBackAndForward() {
        NavigationHistory history = ThreeEntries();
        Assert.That(history.EntriesBehind, Is.EqualTo((HistoryEntry[])[_second, _first]));
        history.GoBackCommand.Execute(null);
        Assert.That(history.Current, Is.SameAs(_second));
        Assert.That(history.EntriesBehind, Is.EqualTo((HistoryEntry[])[_first]));
        Assert.That(history.EntriesAhead, Is.EqualTo((HistoryEntry[])[_third]));
        history.GoBackCommand.Execute(null);
        Assert.That(history.Current, Is.SameAs(_first));
        Assert.That(history.CanGoBack, Is.False);
        Assert.That(history.EntriesAhead, Is.EqualTo((HistoryEntry[])[_second, _third]));
        history.GoForwardCommand.Execute(null);
        Assert.That(history.Current, Is.SameAs(_second));
        Assert.That(history.CanGoForward, Is.True);
    }

    /// <summary>
    /// Back with no entry behind and forward with no entry ahead leave the current entry as it is.
    /// </summary>
    [Test]
    public void BackAndForwardStopAtTheEnds() {
        NavigationHistory history = ThreeEntries();
        history.GoForwardCommand.Execute(null);
        Assert.That(history.Current, Is.SameAs(_third));
        history.GoToCommand.Execute(_first);
        history.GoBackCommand.Execute(null);
        Assert.That(history.Current, Is.SameAs(_first));
    }

    /// <summary>
    /// Going to a chosen entry makes it current, either way.
    /// </summary>
    [Test]
    public void GoesToAChosenEntry() {
        NavigationHistory history = ThreeEntries();
        history.GoToCommand.Execute(_first);
        Assert.That(history.Current, Is.SameAs(_first));
        history.GoToCommand.Execute(_third);
        Assert.That(history.Current, Is.SameAs(_third));
    }

    /// <summary>
    /// An entry added after going back drops the entries that were ahead.
    /// </summary>
    [Test]
    public void AddingAfterGoingBackDropsTheEntriesAhead() {
        NavigationHistory history = ThreeEntries();
        HistoryEntry other = new("Other");
        history.GoToCommand.Execute(_first);
        history.Add(other);
        Assert.That(history.Current, Is.SameAs(other));
        Assert.That(history.EntriesBehind, Is.EqualTo((HistoryEntry[])[_first]));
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
        history.GoToCommand.Execute(_first);
        history.Add(other);
        Assert.That(() => history.GoToCommand.Execute(_third), Throws.Nothing);
        Assert.That(history.Current, Is.SameAs(other));
    }
}