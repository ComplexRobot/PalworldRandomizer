using Avalonia.Controls;
using Avalonia.Headless.NUnit;
using Avalonia.Input;
using Avalonia.Interactivity;
using Avalonia.Media;
using NUnit.Framework;
using PalworldRandomizer.Avalonia;
using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.ViewModels;

namespace ShellTests;

/// <summary>
/// Headless tests of the shell's keys on Windows and Linux and on macOS, of the text that keys type and of the back and
/// forward buttons of the mouse, handed by a <see cref="ShellInputHandler"/> on a control in a test window of the real
/// app to a <see cref="ShellInput"/>.
/// </summary>
public sealed class ShellInputHandlerTests {
    /// <summary>
    /// The width of the test window.
    /// </summary>
    private const double _windowWidth = 800;

    /// <summary>
    /// The height of the test window.
    /// </summary>
    private const double _windowHeight = 600;

    /// <summary>
    /// How many tabs the digit keys select by number.
    /// </summary>
    private const int _numberedTabCount = 9;

    /// <summary>
    /// The text typed into the search box before a shortcut.
    /// </summary>
    private const string _typedText = "a";

    /// <summary>
    /// The text that the keys of <see cref="AssertTypedText"/> leave in the search box: the characters of the keys
    /// without Control or Command, or with Alt as well.
    /// </summary>
    private const string _textOfTypingKeys = "aq#é€ñ!b";

    /// <summary>
    /// Ctrl+T adds a tab after the last entry and selects it.
    /// </summary>
    [AvaloniaTest]
    public void CtrlTAddsATab() {
        ShownShell shown = new();
        shown.Press(Key.T, RawInputModifiers.Control);
        Assert.That(shown.Shell.Entries, Has.Count.EqualTo(2));
        Assert.That(shown.Shell.SelectedTab, Is.SameAs(shown.Shell.Entries[1]));
    }

    /// <summary>
    /// Ctrl+W closes the selected tab, and Ctrl+Shift+T brings it back.
    /// </summary>
    [AvaloniaTest]
    public void CtrlWClosesTheSelectedTabAndCtrlShiftTBringsItBack() {
        ShownShell shown = new();
        shown.Shell.NewTabCommand.Execute(null);
        ITabViewModel closed = shown.Shell.SelectedTab;
        shown.Press(Key.W, RawInputModifiers.Control);
        Assert.That(shown.Shell.Entries[1], Is.InstanceOf<IClosedTabViewModel>());
        Assert.That(shown.Shell.SelectedTab, Is.Not.SameAs(closed));
        shown.Press(Key.T, RawInputModifiers.Control | RawInputModifiers.Shift);
        Assert.That(shown.Shell.Entries[1], Is.SameAs(closed));
        Assert.That(shown.Shell.SelectedTab, Is.SameAs(closed));
    }

    /// <summary>
    /// Ctrl+Tab selects the next tab, and Ctrl+Shift+Tab the previous one.
    /// </summary>
    [AvaloniaTest]
    public void CtrlTabAndCtrlShiftTabSelectTheNextAndThePreviousTab() {
        ShownShell shown = new();
        ITabViewModel first = shown.Shell.SelectedTab;
        shown.Shell.NewTabCommand.Execute(null);
        ITabViewModel second = shown.Shell.SelectedTab;
        shown.Press(Key.Tab, RawInputModifiers.Control | RawInputModifiers.Shift);
        Assert.That(shown.Shell.SelectedTab, Is.SameAs(first));
        shown.Press(Key.Tab, RawInputModifiers.Control);
        Assert.That(shown.Shell.SelectedTab, Is.SameAs(second));
    }

    /// <summary>
    /// Ctrl+1 to Ctrl+9 each select the tab of their number.
    /// </summary>
    [AvaloniaTest]
    public void CtrlAndADigitSelectTheTabOfThatNumber() {
        ShownShell shown = new();
        List<ITabViewModel> tabs = shown.TabsUpTo(_numberedTabCount);
        Enumerable.Range(1, _numberedTabCount).Reverse().ToList().ForEach(number => {
            shown.Press(Key.D0 + number, RawInputModifiers.Control);
            Assert.That(shown.Shell.SelectedTab, Is.SameAs(tabs[number - 1]));
        });
    }

    /// <summary>
    /// The Back key and Alt+Left go back in the history of the selected tab's page, and the Forward key and
    /// Alt+Right go forward.
    /// </summary>
    [AvaloniaTest]
    public void BackKeysMoveTheCurrentEntry() {
        ShownShell shown = new();
        List<HistoryEntry> entries = shown.HistoryOfThreeEntries();
        INavigationHistory history = shown.Shell.SelectedTab.Page.History;
        shown.Press(Key.BrowserBack, RawInputModifiers.None);
        Assert.That(history.Current, Is.SameAs(entries[1]));
        shown.Press(Key.Left, RawInputModifiers.Alt);
        Assert.That(history.Current, Is.SameAs(entries[0]));
        shown.Press(Key.BrowserForward, RawInputModifiers.None);
        Assert.That(history.Current, Is.SameAs(entries[1]));
        shown.Press(Key.Right, RawInputModifiers.Alt);
        Assert.That(history.Current, Is.SameAs(entries[2]));
    }

    /// <summary>
    /// The back and forward buttons of the mouse go back and forward in the history of the selected tab's page, and
    /// the top level still raises its own back request, unhandled.
    /// </summary>
    [AvaloniaTest]
    public void MouseSideButtonsMoveTheCurrentEntry() {
        ShownShell shown = new();
        List<HistoryEntry> entries = shown.HistoryOfThreeEntries();
        INavigationHistory history = shown.Shell.SelectedTab.Page.History;
        List<RoutedEventArgs> backRequests = [];
        shown.Window.BackRequested += (_, request) => backRequests.Add(request);
        TestInput.Click(shown.Host, MouseButton.XButton1);
        Assert.That(history.Current, Is.SameAs(entries[1]));
        Assert.That(backRequests.Select(request => request.Handled), Is.EqualTo((bool[])[false]));
        TestInput.Click(shown.Host, MouseButton.XButton2);
        Assert.That(history.Current, Is.SameAs(entries[2]));
    }

    /// <summary>
    /// With a search box focused, Ctrl and a digit type nothing into it, though the key raises the
    /// text input of its digit as a platform does, and Ctrl+Tab leaves the focus in the box.
    /// </summary>
    [AvaloniaTest]
    public void ShortcutsTypeNothingIntoTheFocusedSearchBox() {
        ShownShell shown = new();
        TextBox searchBox = shown.FocusSearchBox();
        TestInput.PressTyping(shown.Window, Key.A, RawInputModifiers.None, _typedText);
        Assert.That(searchBox.Text, Is.EqualTo(_typedText));
        TestInput.PressTyping(shown.Window, Key.D1, RawInputModifiers.Control, "1");
        TestInput.PressTyping(shown.Window, Key.D9, RawInputModifiers.Control, "9");
        Assert.That(searchBox.Text, Is.EqualTo(_typedText));
        shown.Press(Key.Tab, RawInputModifiers.Control);
        Assert.That(searchBox.IsFocused, Is.True);
    }

    /// <summary>
    /// With a search box focused and nothing to go back or forward to, Alt+Left and Alt+Right reach
    /// the box unhandled.
    /// </summary>
    [AvaloniaTest]
    public void BackKeysWithNoHistoryReachTheFocusedSearchBoxUnhandled() {
        ShownShell shown = new();
        List<bool> handledOnArrival = KeysHandledOnArrival(shown.FocusSearchBox());
        shown.Press(Key.Left, RawInputModifiers.Alt);
        shown.Press(Key.Right, RawInputModifiers.Alt);
        Assert.That(handledOnArrival, Is.EqualTo((bool[])[false, false]));
    }

    /// <summary>
    /// With a search box focused and no pop-up list open, Escape, Down and Up reach the box unhandled.
    /// </summary>
    [AvaloniaTest]
    public void ListKeysWithNoOpenListReachTheFocusedSearchBoxUnhandled() {
        ShownShell shown = new();
        List<bool> handledOnArrival = KeysHandledOnArrival(shown.FocusSearchBox());
        shown.Press(Key.Escape, RawInputModifiers.None);
        shown.Press(Key.Down, RawInputModifiers.None);
        shown.Press(Key.Up, RawInputModifiers.None);
        Assert.That(handledOnArrival, Is.EqualTo((bool[])[false, false, false]));
    }

    /// <summary>
    /// With nothing to go back or forward to, the back and forward buttons of the mouse reach the control unhandled.
    /// </summary>
    [AvaloniaTest]
    public void MouseSideButtonsWithNoHistoryReachTheControlUnhandled() {
        ShownShell shown = new();
        List<bool> handledOnArrival = [];
        shown.Host.AddHandler(InputElement.PointerPressedEvent, (_, press) => handledOnArrival.Add(press.Handled),
            RoutingStrategies.Tunnel, handledEventsToo: true);
        TestInput.Click(shown.Host, MouseButton.XButton1);
        TestInput.Click(shown.Host, MouseButton.XButton2);
        Assert.That(handledOnArrival, Is.EqualTo((bool[])[false, false]));
    }

    /// <summary>
    /// On macOS, Command+T adds a tab and selects it, Command+W closes the selected tab and Command+Shift+T brings it
    /// back. A browser keeps Command+T and Command+W for itself, so only a headless test can press them.
    /// </summary>
    [AvaloniaTest]
    public void MacCommandKeysAddCloseAndRestoreTabs() {
        ShownShell shown = new(ShortcutSystem.MacOS);
        shown.Press(Key.T, RawInputModifiers.Meta);
        Assert.That(shown.Shell.Entries, Has.Count.EqualTo(2));
        ITabViewModel added = shown.Shell.SelectedTab;
        Assert.That(added, Is.SameAs(shown.Shell.Entries[1]));
        shown.Press(Key.W, RawInputModifiers.Meta);
        Assert.That(shown.Shell.Entries[1], Is.InstanceOf<IClosedTabViewModel>());
        shown.Press(Key.T, RawInputModifiers.Meta | RawInputModifiers.Shift);
        Assert.That(shown.Shell.Entries[1], Is.SameAs(added));
        Assert.That(shown.Shell.SelectedTab, Is.SameAs(added));
    }

    /// <summary>
    /// On macOS, Command and a digit select the tab of that number.
    /// </summary>
    [AvaloniaTest]
    public void MacCommandAndADigitSelectTheTabOfThatNumber() {
        ShownShell shown = new(ShortcutSystem.MacOS);
        List<ITabViewModel> tabs = shown.TabsUpTo(_numberedTabCount);
        Enumerable.Range(1, _numberedTabCount).Reverse().ToList().ForEach(number => {
            shown.Press(Key.D0 + number, RawInputModifiers.Meta);
            Assert.That(shown.Shell.SelectedTab, Is.SameAs(tabs[number - 1]));
        });
    }

    /// <summary>
    /// On macOS, Control+T, Control+W, Control+Shift+T and Control and each digit from 1 to 9 change no tab and select
    /// none. The selected tab is the tenth, which no digit selects.
    /// </summary>
    [AvaloniaTest]
    public void MacControlKeysLeaveTheTabsAlone() {
        ShownShell shown = new(ShortcutSystem.MacOS);
        List<object> entries = shown.TabsAndAClosedOne(_numberedTabCount + 1);
        ITabViewModel selected = shown.Shell.SelectedTab;
        shown.Press(Key.T, RawInputModifiers.Control);
        shown.Press(Key.W, RawInputModifiers.Control);
        shown.Press(Key.T, RawInputModifiers.Control | RawInputModifiers.Shift);
        Enumerable.Range(1, _numberedTabCount).ToList()
            .ForEach(number => shown.Press(Key.D0 + number, RawInputModifiers.Control));
        Assert.That(shown.Shell.Entries, Is.EqualTo(entries));
        Assert.That(shown.Shell.SelectedTab, Is.SameAs(selected));
    }

    /// <summary>
    /// On Windows and Linux, the Command key, which is the Windows or Super key there, with T, W, Shift+T, a digit or a
    /// square bracket changes no tab and selects none.
    /// </summary>
    [AvaloniaTest]
    public void CommandKeysLeaveTheTabsAloneOnWindowsAndLinux() {
        ShownShell shown = new();
        List<object> entries = shown.TabsAndAClosedOne(2);
        ITabViewModel selected = shown.Shell.SelectedTab;
        shown.Press(Key.T, RawInputModifiers.Meta);
        shown.Press(Key.W, RawInputModifiers.Meta);
        shown.Press(Key.T, RawInputModifiers.Meta | RawInputModifiers.Shift);
        shown.Press(Key.D1, RawInputModifiers.Meta);
        shown.Press(Key.OemOpenBrackets, RawInputModifiers.Meta | RawInputModifiers.Shift);
        shown.Press(Key.OemCloseBrackets, RawInputModifiers.Meta | RawInputModifiers.Shift);
        Assert.That(shown.Shell.Entries, Is.EqualTo(entries));
        Assert.That(shown.Shell.SelectedTab, Is.SameAs(selected));
    }

    /// <summary>
    /// On macOS, Shift+Command+[ and Control+Shift+Tab select the previous tab, and Shift+Command+] and Control+Tab the
    /// next one. The system's keyboard navigation and a browser's own tab keys keep some of these from the app, so a
    /// headless test presses them.
    /// </summary>
    [AvaloniaTest]
    public void MacCyclingKeysSelectTheNextAndThePreviousTab() {
        ShownShell shown = new(ShortcutSystem.MacOS);
        List<ITabViewModel> tabs = shown.TabsUpTo(2);
        shown.Press(Key.OemOpenBrackets, RawInputModifiers.Meta | RawInputModifiers.Shift);
        Assert.That(shown.Shell.SelectedTab, Is.SameAs(tabs[0]));
        shown.Press(Key.OemCloseBrackets, RawInputModifiers.Meta | RawInputModifiers.Shift);
        Assert.That(shown.Shell.SelectedTab, Is.SameAs(tabs[1]));
        shown.Press(Key.Tab, RawInputModifiers.Control | RawInputModifiers.Shift);
        Assert.That(shown.Shell.SelectedTab, Is.SameAs(tabs[0]));
        shown.Press(Key.Tab, RawInputModifiers.Control);
        Assert.That(shown.Shell.SelectedTab, Is.SameAs(tabs[1]));
    }

    /// <summary>
    /// On macOS, Command+[ goes back in the history of the selected tab's page and Command+] forward, and the Back and
    /// Forward keys still do. Before the page has an entry behind or ahead, Command+[ and Command+] reach the focused
    /// search box unhandled, type nothing and leave the second of two tabs selected.
    /// </summary>
    [AvaloniaTest]
    public void MacBackKeysMoveTheCurrentEntry() {
        ShownShell shown = new(ShortcutSystem.MacOS);
        ITabViewModel selected = shown.TabsUpTo(2)[1];
        TextBox searchBox = shown.FocusSearchBox();
        TestInput.PressTyping(shown.Window, Key.A, RawInputModifiers.None, _typedText);
        List<bool> handledOnArrival = KeysHandledOnArrival(searchBox);
        TestInput.PressTyping(shown.Window, Key.OemOpenBrackets, RawInputModifiers.Meta, "[");
        TestInput.PressTyping(shown.Window, Key.OemCloseBrackets, RawInputModifiers.Meta, "]");
        Assert.That(shown.Shell.SelectedTab, Is.SameAs(selected));
        Assert.That(searchBox.Text, Is.EqualTo(_typedText));
        Assert.That(handledOnArrival, Is.EqualTo((bool[])[false, false]));
        List<HistoryEntry> entries = shown.HistoryOfThreeEntries();
        INavigationHistory history = shown.Shell.SelectedTab.Page.History;
        shown.Press(Key.OemOpenBrackets, RawInputModifiers.Meta);
        Assert.That(history.Current, Is.SameAs(entries[1]));
        shown.Press(Key.BrowserBack, RawInputModifiers.None);
        Assert.That(history.Current, Is.SameAs(entries[0]));
        shown.Press(Key.OemCloseBrackets, RawInputModifiers.Meta);
        Assert.That(history.Current, Is.SameAs(entries[1]));
        shown.Press(Key.BrowserForward, RawInputModifiers.None);
        Assert.That(history.Current, Is.SameAs(entries[2]));
    }

    /// <summary>
    /// On macOS, with entries behind and ahead in the history, Option+Left and Option+Right reach the focused search
    /// box unhandled, for the box to move its caret by a word as a Mac does, and leave the history where it was.
    /// </summary>
    [AvaloniaTest]
    public void MacOptionArrowsReachTheFocusedSearchBoxUnhandled() {
        ShownShell shown = new(ShortcutSystem.MacOS);
        List<HistoryEntry> entries = shown.HistoryOfThreeEntries();
        INavigationHistory history = shown.Shell.SelectedTab.Page.History;
        history.GoBackCommand.Execute(null);
        List<bool> handledOnArrival = KeysHandledOnArrival(shown.FocusSearchBox());
        shown.Press(Key.Left, RawInputModifiers.Alt);
        shown.Press(Key.Right, RawInputModifiers.Alt);
        Assert.That(handledOnArrival, Is.EqualTo((bool[])[false, false]));
        Assert.That(history.Current, Is.SameAs(entries[1]));
    }

    /// <summary>
    /// On macOS, the back and forward buttons of the mouse go back and forward in the history of the selected tab's
    /// page.
    /// </summary>
    [AvaloniaTest]
    public void MacMouseSideButtonsMoveTheCurrentEntry() {
        ShownShell shown = new(ShortcutSystem.MacOS);
        List<HistoryEntry> entries = shown.HistoryOfThreeEntries();
        INavigationHistory history = shown.Shell.SelectedTab.Page.History;
        TestInput.Click(shown.Host, MouseButton.XButton1);
        Assert.That(history.Current, Is.SameAs(entries[1]));
        TestInput.Click(shown.Host, MouseButton.XButton2);
        Assert.That(history.Current, Is.SameAs(entries[2]));
    }

    /// <summary>
    /// On Windows and Linux, any key held with Control or Command types nothing into the focused search box, though
    /// the key raises the text input of its character as a browser build does, whether the key runs a command or not.
    /// Keys held with Alt as well, as Alt Gr is, and keys without Control or Command type their text.
    /// </summary>
    [AvaloniaTest]
    public void KeysWithControlOrCommandTypeNothingOnWindowsAndLinux() => AssertTypedText(new());

    /// <summary>
    /// On macOS, any key held with Control or Command types nothing into the focused search box, though the key raises
    /// the text input of its character as a browser build does, whether the key runs a command or not. Keys held with
    /// Option as well and keys without Control or Command type their text.
    /// </summary>
    [AvaloniaTest]
    public void KeysWithControlOrCommandTypeNothingOnMac() => AssertTypedText(new(ShortcutSystem.MacOS));

    /// <summary>
    /// Records, for each key pressed from now on while <paramref name="searchBox"/> has the focus, whether the press
    /// was already handled when it reached the box, and returns the list it records into.
    /// </summary>
    private static List<bool> KeysHandledOnArrival(TextBox searchBox) {
        List<bool> handledOnArrival = [];
        searchBox.AddHandler(InputElement.KeyDownEvent, (_, press) => handledOnArrival.Add(press.Handled),
            RoutingStrategies.Tunnel, handledEventsToo: true);
        return handledOnArrival;
    }

    /// <summary>
    /// Focuses a search box in <paramref name="shown"/> and presses keys that each raise the text input of their
    /// character: keys held with Control or Command, and keys without them or with Alt as well. Checks that the box
    /// then holds the characters of the second kind alone, <see cref="_textOfTypingKeys"/>, and that no key added a
    /// tab.
    /// </summary>
    private static void AssertTypedText(ShownShell shown) {
        TextBox searchBox = shown.FocusSearchBox();
        TestInput.PressTyping(shown.Window, Key.A, RawInputModifiers.None, _typedText);
        TestInput.PressTyping(shown.Window, Key.Q, RawInputModifiers.Control, "q");
        TestInput.PressTyping(shown.Window, Key.Q, RawInputModifiers.Meta, "q");
        TestInput.PressTyping(shown.Window, Key.D1, RawInputModifiers.Meta, "1");
        TestInput.PressTyping(shown.Window, Key.D1, RawInputModifiers.Control | RawInputModifiers.Shift, "!");
        TestInput.PressTyping(shown.Window, Key.OemOpenBrackets, RawInputModifiers.Control, "[");
        TestInput.PressTyping(shown.Window, Key.OemOpenBrackets, RawInputModifiers.Meta, "[");
        TestInput.PressTyping(shown.Window, Key.OemCloseBrackets, RawInputModifiers.Meta, "]");
        TestInput.PressTyping(shown.Window, Key.Q, RawInputModifiers.None, "q");
        TestInput.PressTyping(shown.Window, Key.D3, RawInputModifiers.Control | RawInputModifiers.Alt, "#");
        TestInput.PressTyping(shown.Window, Key.E, RawInputModifiers.Meta | RawInputModifiers.Alt, "é");
        TestInput.PressTyping(shown.Window, Key.E, RawInputModifiers.Control | RawInputModifiers.Alt, "€");
        TestInput.PressTyping(shown.Window, Key.N, RawInputModifiers.Alt, "ñ");
        TestInput.PressTyping(shown.Window, Key.D1, RawInputModifiers.Shift, "!");
        TestInput.PressTyping(shown.Window, Key.B, RawInputModifiers.None, "b");
        Assert.That(searchBox.Text, Is.EqualTo(_textOfTypingKeys));
        Assert.That(shown.Shell.Entries, Has.Count.EqualTo(1));
    }

    /// <summary>
    /// A shell from <see cref="TestShell.Create"/> whose input handler listens on a control in a test window.
    /// </summary>
    private sealed class ShownShell {
        /// <summary>
        /// Shows an empty control with an input handler for a new shell on English, whose shell input takes the keys
        /// of <paramref name="system"/>.
        /// </summary>
        public ShownShell(ShortcutSystem system = ShortcutSystem.WindowsAndLinux) {
            Shell = TestShell.Create(ShellTestData.English(), ShellTestData.Version, BuildKind.Desktop).Shell;
            Host = new() { Background = Brushes.Transparent };
            _ = new ShellInputHandler(Host, new ShellInput(Shell, [], system));
            Window = TestWindows.Show(Host, _windowWidth, _windowHeight);
            TestInput.Settle(Window);
        }

        /// <summary>
        /// The shell.
        /// </summary>
        public ShellViewModel Shell { get; }

        /// <summary>
        /// The control the input handler was built from, which fills the window.
        /// </summary>
        public Border Host { get; }

        /// <summary>
        /// The test window that holds the control.
        /// </summary>
        public Window Window { get; }

        /// <summary>
        /// Presses and releases <paramref name="key"/> with <paramref name="modifiers"/> in the window.
        /// </summary>
        public void Press(Key key, RawInputModifiers modifiers) => TestInput.Press(Window, key, modifiers);

        /// <summary>
        /// Puts a text box into the control, focuses it and returns it.
        /// </summary>
        public TextBox FocusSearchBox() {
            TextBox searchBox = new();
            Host.Child = searchBox;
            TestInput.Settle(Window);
            searchBox.Focus();
            Assert.That(searchBox.IsFocused, Is.True);
            return searchBox;
        }

        /// <summary>
        /// Adds tabs until the shell has <paramref name="count"/>, which selects the last, and returns them in order.
        /// </summary>
        public List<ITabViewModel> TabsUpTo(int count) {
            Enumerable.Range(1, count - 1).ToList().ForEach(_ => Shell.NewTabCommand.Execute(null));
            return [.. Shell.Entries.Cast<ITabViewModel>()];
        }

        /// <summary>
        /// Adds tabs until the shell has one more than <paramref name="openTabCount"/> and closes the last, checks that
        /// this selects the tab before it, and returns the shell's entries: the tabs, the last as an Undo item.
        /// </summary>
        public List<object> TabsAndAClosedOne(int openTabCount) {
            List<ITabViewModel> tabs = TabsUpTo(openTabCount + 1);
            Shell.CloseSelectedTabCommand.Execute(null);
            Assert.That(Shell.Entries[openTabCount], Is.InstanceOf<IClosedTabViewModel>());
            Assert.That(Shell.SelectedTab, Is.SameAs(tabs[openTabCount - 1]));
            return [.. Shell.Entries];
        }

        /// <summary>
        /// Puts a title page into the selected tab, adds two entries to its history and returns its three entries,
        /// oldest first, with the last one current.
        /// </summary>
        public List<HistoryEntry> HistoryOfThreeEntries() {
            TestPages.Choose(Shell.SelectedTab, AppPage.SpawnEditor);
            INavigationHistory history = Shell.SelectedTab.Page.History;
            List<HistoryEntry> entries = [history.Current, new("Second"), new("Third")];
            entries.Skip(1).ToList().ForEach(history.Add);
            return entries;
        }
    }
}