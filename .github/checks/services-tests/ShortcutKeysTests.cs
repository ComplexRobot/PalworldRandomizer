using System.Text.Json;
using NUnit.Framework;
using PalworldRandomizer.Core.Notifications;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Errors;
using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.Startup;
using PalworldRandomizer.Presentation.ToastDisplay;
using PalworldRandomizer.Presentation.ViewModels;
using PalworldRandomizer.Presentation.Wire;
using static ServicesTests.WireMessages;

namespace ServicesTests;

/// <summary>
/// Tests of what the shell's keys do to its tabs and pages on Windows and Linux and on macOS, with no UI. Each key
/// goes to the shell as a renderer sends it, as a report that says whether the input policy named the key. The table
/// headless_tests.py of the platform tests names these tests for the keys that a browser keeps for itself.
/// </summary>
[FixtureLifeCycle(LifeCycle.InstancePerTestCase)]
public sealed class ShortcutKeysTests {
    /// <summary>
    /// How many tabs the digit keys select by number.
    /// </summary>
    private const int _numberedTabCount = 9;

    /// <summary>
    /// The key that goes back on Windows and Linux, which on a Mac moves the caret by a word.
    /// </summary>
    private static readonly KeyPress _altLeft = new(ShellKey.Left, ShellKeyModifiers.Alt);

    /// <summary>
    /// The key that goes forward on Windows and Linux, which on a Mac moves the caret by a word.
    /// </summary>
    private static readonly KeyPress _altRight = new(ShellKey.Right, ShellKeyModifiers.Alt);

    /// <summary>
    /// The key that goes back on a Mac.
    /// </summary>
    private static readonly KeyPress _commandOpenBracket = new(ShellKey.OpenBracket, ShellKeyModifiers.Command);

    /// <summary>
    /// The key that goes forward on a Mac.
    /// </summary>
    private static readonly KeyPress _commandCloseBracket = new(ShellKey.CloseBracket, ShellKeyModifiers.Command);

    /// <summary>
    /// The key that selects the next tab on every system.
    /// </summary>
    private static readonly KeyPress _controlTab = new(ShellKey.Tab, ShellKeyModifiers.Control);

    /// <summary>
    /// The key that selects the previous tab on every system.
    /// </summary>
    private static readonly KeyPress _controlShiftTab =
        new(ShellKey.Tab, ShellKeyModifiers.Control | ShellKeyModifiers.Shift);

    /// <summary>
    /// The thread of the app, whose posted work runs only when a key is pressed.
    /// </summary>
    private readonly QueuedContext _context = new();

    /// <summary>
    /// Makes the thread of the test the thread of the app.
    /// </summary>
    public ShortcutKeysTests() => _context.Enter();

    /// <summary>
    /// Gives the test's thread back its synchronization context.
    /// </summary>
    [TearDown]
    public void GiveBackTheContext() => _context.Leave();

    /// <summary>
    /// Ctrl+T adds a tab and selects it, Ctrl+W closes the selected tab and Ctrl+Shift+T brings it back.
    /// </summary>
    [Test]
    public void CtrlKeysAddCloseAndRestoreTabs() =>
        AssertTabKeys(ShortcutSystem.WindowsAndLinux, ShellKeyModifiers.Control);

    /// <summary>
    /// On macOS, Command+T adds a tab and selects it, Command+W closes the selected tab and Command+Shift+T brings it
    /// back.
    /// </summary>
    [Test]
    public void MacCommandKeysAddCloseAndRestoreTabs() =>
        AssertTabKeys(ShortcutSystem.MacOS, ShellKeyModifiers.Command);

    /// <summary>
    /// Ctrl+1 to Ctrl+9 each select the tab of their number.
    /// </summary>
    [Test]
    public void CtrlAndADigitSelectTheTabOfThatNumber() =>
        AssertDigits(ShortcutSystem.WindowsAndLinux, ShellKeyModifiers.Control);

    /// <summary>
    /// On macOS, Command+1 to Command+9 each select the tab of their number.
    /// </summary>
    [Test]
    public void MacCommandAndADigitSelectTheTabOfThatNumber() =>
        AssertDigits(ShortcutSystem.MacOS, ShellKeyModifiers.Command);

    /// <summary>
    /// Ctrl+Shift+Tab selects the previous tab, and Ctrl+Tab the next one.
    /// </summary>
    [Test]
    public void CtrlTabAndCtrlShiftTabSelectTheNextAndThePreviousTab() =>
        AssertCyclingKeys(ShortcutSystem.WindowsAndLinux, _controlShiftTab, _controlTab);

    /// <summary>
    /// On macOS, Shift+Command+[ and Control+Shift+Tab select the previous tab, and Shift+Command+] and Control+Tab the
    /// next one.
    /// </summary>
    [Test]
    public void MacCyclingKeysSelectTheNextAndThePreviousTab() {
        const ShellKeyModifiers shiftCommand = ShellKeyModifiers.Shift | ShellKeyModifiers.Command;
        AssertCyclingKeys(ShortcutSystem.MacOS, new(ShellKey.OpenBracket, shiftCommand),
            new(ShellKey.CloseBracket, shiftCommand));
        AssertCyclingKeys(ShortcutSystem.MacOS, _controlShiftTab, _controlTab);
    }

    /// <summary>
    /// Alt+Left and the Back key go back in the history of the selected tab's page, and Alt+Right and the Forward key
    /// go forward.
    /// </summary>
    [Test]
    public void BackKeysMoveTheCurrentEntry() =>
        AssertBackKeys(ShortcutSystem.WindowsAndLinux, _altLeft, _altRight);

    /// <summary>
    /// On macOS, Command+[ and the Back key go back in the history of the selected tab's page, and Command+] and the
    /// Forward key go forward.
    /// </summary>
    [Test]
    public void MacBackKeysMoveTheCurrentEntry() =>
        AssertBackKeys(ShortcutSystem.MacOS, _commandOpenBracket, _commandCloseBracket);

    /// <summary>
    /// With nothing to go back or forward to, Alt+Left and Alt+Right keep their default action and change nothing.
    /// </summary>
    [Test]
    public void BackKeysWithNoHistoryKeepTheirDefault() =>
        AssertKeepTheirDefault(ShellWithTabs(ShortcutSystem.WindowsAndLinux, 2), [_altLeft, _altRight]);

    /// <summary>
    /// On macOS, with nothing to go back or forward to, Command+[ and Command+] keep their default action and change
    /// nothing.
    /// </summary>
    [Test]
    public void MacBackKeysWithNoHistoryKeepTheirDefault() =>
        AssertKeepTheirDefault(ShellWithTabs(ShortcutSystem.MacOS, 2), [_commandOpenBracket, _commandCloseBracket]);

    /// <summary>
    /// On macOS, with entries behind and ahead in the history, Option+Left and Option+Right keep their default action,
    /// which moves the caret of a text box by a word, and change nothing.
    /// </summary>
    [Test]
    public void MacOptionArrowsKeepTheirDefault() {
        LinkedShell linked = new(ShortcutSystem.MacOS, _context);
        EnglishShell.AddHistory(linked.Shell);
        linked.Shell.SelectedTab.Page.History.GoBackCommand.Execute(null);
        AssertKeepTheirDefault(linked, [_altLeft, _altRight]);
    }

    /// <summary>
    /// On macOS, Control+T, Control+W, Control+Shift+T and Control and each digit from 1 to 9 keep their default action
    /// and change nothing. The selected tab is the tenth, which no digit selects, and a closed tab stands after it.
    /// </summary>
    [Test]
    public void MacControlKeysLeaveTheTabsAlone() {
        LinkedShell linked = ShellWithTabs(ShortcutSystem.MacOS, _numberedTabCount + 2);
        linked.Shell.CloseSelectedTabCommand.Execute(null);
        Assert.That(linked.Shell.SelectedTab, Is.SameAs(linked.Shell.Entries[_numberedTabCount]));
        AssertKeepTheirDefault(linked, [
            new(ShellKey.LetterT, ShellKeyModifiers.Control),
            new(ShellKey.LetterW, ShellKeyModifiers.Control),
            new(ShellKey.LetterT, ShellKeyModifiers.Control | ShellKeyModifiers.Shift),
            .. Enumerable.Range(1, _numberedTabCount).Select(static number => Digit(number, ShellKeyModifiers.Control)),
        ]);
    }

    /// <summary>
    /// Checks on a shell of <paramref name="system"/> with one tab that T with <paramref name="modifier"/> adds a tab
    /// and selects it, W with it closes that tab, which selects the first, and T with it and Shift brings the tab back.
    /// </summary>
    private void AssertTabKeys(ShortcutSystem system, ShellKeyModifiers modifier) {
        LinkedShell linked = new(system, _context);
        ShellViewModel shell = linked.Shell;
        ITabViewModel first = shell.SelectedTab;
        linked.Press(new(ShellKey.LetterT, modifier));
        Assert.That(shell.Entries, Has.Count.EqualTo(2));
        ITabViewModel added = shell.SelectedTab;
        Assert.That(added, Is.SameAs(shell.Entries[1]));
        linked.Press(new(ShellKey.LetterW, modifier));
        Assert.That(shell.Entries[1], Is.InstanceOf<IClosedTabViewModel>());
        Assert.That(shell.SelectedTab, Is.SameAs(first));
        linked.Press(new(ShellKey.LetterT, modifier | ShellKeyModifiers.Shift));
        Assert.That(shell.Entries[1], Is.SameAs(added));
        Assert.That(shell.SelectedTab, Is.SameAs(added));
    }

    /// <summary>
    /// Checks on a shell of <paramref name="system"/> with a tab for each digit from 1 to 9 that each digit with
    /// <paramref name="modifier"/> selects the tab of its number.
    /// </summary>
    private void AssertDigits(ShortcutSystem system, ShellKeyModifiers modifier) {
        LinkedShell linked = ShellWithTabs(system, _numberedTabCount);
        Enumerable.Range(1, _numberedTabCount).ToList().ForEach(number => {
            linked.Press(Digit(number, modifier));
            Assert.That(linked.Shell.SelectedTab, Is.SameAs(linked.Shell.Entries[number - 1]), $"{number}");
        });
    }

    /// <summary>
    /// Checks on a shell of <paramref name="system"/> with three tabs, the last one selected, that
    /// <paramref name="previous"/> selects the second and <paramref name="next"/> the third again.
    /// </summary>
    private void AssertCyclingKeys(ShortcutSystem system, KeyPress previous, KeyPress next) {
        LinkedShell linked = ShellWithTabs(system, 3);
        linked.Press(previous);
        Assert.That(linked.Shell.SelectedTab, Is.SameAs(linked.Shell.Entries[1]));
        linked.Press(next);
        Assert.That(linked.Shell.SelectedTab, Is.SameAs(linked.Shell.Entries[2]));
    }

    /// <summary>
    /// Checks on a shell of <paramref name="system"/>, whose page stands on the last of three history entries, that
    /// <paramref name="back"/> and then the Back key go back to the first entry, and <paramref name="forward"/> and
    /// then the Forward key go forward to the last.
    /// </summary>
    private void AssertBackKeys(ShortcutSystem system, KeyPress back, KeyPress forward) {
        LinkedShell linked = new(system, _context);
        List<HistoryEntry> entries = EnglishShell.AddHistory(linked.Shell);
        INavigationHistory history = linked.Shell.SelectedTab.Page.History;
        linked.Press(back);
        Assert.That(history.Current, Is.SameAs(entries[1]));
        linked.Press(new(ShellKey.BrowserBack, ShellKeyModifiers.None));
        Assert.That(history.Current, Is.SameAs(entries[0]));
        linked.Press(forward);
        Assert.That(history.Current, Is.SameAs(entries[1]));
        linked.Press(new(ShellKey.BrowserForward, ShellKeyModifiers.None));
        Assert.That(history.Current, Is.SameAs(entries[2]));
    }

    /// <summary>
    /// Checks that the renderer cancels the default action of none of <paramref name="presses"/>, and that they leave
    /// the tabs, the selected tab and the history of its page as they were.
    /// </summary>
    private static void AssertKeepTheirDefault(LinkedShell linked, IEnumerable<KeyPress> presses) {
        List<object> entries = [.. linked.Shell.Entries];
        ITabViewModel selected = linked.Shell.SelectedTab;
        HistoryEntry current = selected.Page.History.Current;
        List<KeyPress> canceled = [.. presses.Where(linked.Press)];
        Assert.That(canceled, Is.Empty);
        Assert.That(linked.Shell.Entries, Is.EqualTo(entries));
        Assert.That(linked.Shell.SelectedTab, Is.SameAs(selected));
        Assert.That(selected.Page.History.Current, Is.SameAs(current));
    }

    /// <summary>
    /// A shell of <paramref name="system"/> with <paramref name="count"/> tabs, the last one selected.
    /// </summary>
    private LinkedShell ShellWithTabs(ShortcutSystem system, int count) {
        LinkedShell linked = new(system, _context);
        Enumerable.Range(1, count - 1).ToList().ForEach(_ => linked.Shell.NewTabCommand.Execute(null));
        return linked;
    }

    /// <summary>
    /// The press of the digit key of <paramref name="number"/>, from 1 to 9, with <paramref name="modifier"/> held.
    /// </summary>
    private static KeyPress Digit(int number, ShellKeyModifiers modifier) =>
        new(ShellKey.Digit1 + (number - 1), modifier);

    /// <summary>
    /// A shell linked to a stand-in for a renderer, which follows the input policy and reports key presses.
    /// </summary>
    private sealed class LinkedShell {
        /// <summary>
        /// The thread of the app.
        /// </summary>
        private readonly QueuedContext _context;

        /// <summary>
        /// The link that takes the reports of the renderer.
        /// </summary>
        private readonly RendererLink _link;

        /// <summary>
        /// The errors that the app reported.
        /// </summary>
        private readonly List<Exception> _errors = [];

        /// <summary>
        /// The input policy that the app sent last.
        /// </summary>
        private JsonElement _policy;

        /// <summary>
        /// The sequence of the last report.
        /// </summary>
        private int _sequence;

        /// <summary>
        /// Links a shell with one tab, whose shell input takes the keys of <paramref name="system"/>, on
        /// <paramref name="context"/>, the context of the test's thread.
        /// </summary>
        public LinkedShell(ShortcutSystem system, QueuedContext context) {
            _context = context;
            StartedApp started = new() {
                ErrorReport = new RecordedErrorReport(_errors),
                Toasts = new ToastList(new Notifier()),
                ShellInput = new ShellInput(Shell, [], system),
                Window = new() { Content = new TextElement() },
            };
            _link = new(started, FollowPolicy);
            _link.Draw();
        }

        /// <summary>
        /// The shell.
        /// </summary>
        public ShellViewModel Shell { get; } = EnglishShell.New();

        /// <summary>
        /// Presses the key as a renderer does. The updates that the app has yet to send arrive first. The renderer then
        /// cancels the default action of the press when the input policy names the key with exactly its modifiers, and
        /// reports the press, which the app must take without an error. Returns whether it canceled the default action.
        /// </summary>
        public bool Press(KeyPress press) {
            _context.RunAll();
            string key = press.Key.ToString();
            List<string> modifiers = [.. Enum.GetValues<ShellKeyModifiers>()
                .Where(modifier => modifier != ShellKeyModifiers.None && press.Modifiers.HasFlag(modifier))
                .Select(static modifier => modifier.ToString())];
            bool canceled = KeyPressesOf(_policy)
                .Any(named => KeyOf(named) == key && ModifiersOf(named).ToHashSet().SetEquals(modifiers));
            _link.Receive(KeyPressReport(++_sequence, key, modifiers, canceled));
            _context.RunAll();
            Assert.That(_errors, Is.Empty);
            return canceled;
        }

        /// <summary>
        /// Keeps the input policy in the update, when it carries one.
        /// </summary>
        private void FollowPolicy(string update) =>
            Operations(update).Where(IsPolicy).ToList().ForEach(policy => _policy = policy);
    }

    /// <summary>
    /// An error report that keeps each exception in <paramref name="errors"/>.
    /// </summary>
    /// <param name="errors">The list that takes each exception.</param>
    private sealed class RecordedErrorReport(List<Exception> errors) : IErrorReport {
        /// <inheritdoc/>
        public void Report(Exception exception) => errors.Add(exception);
    }
}