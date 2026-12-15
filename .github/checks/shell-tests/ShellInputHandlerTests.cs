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
/// Headless tests of the shell's keys and of the back and forward buttons of the mouse, handed by a
/// <see cref="ShellInputHandler"/> on a control in a test window of the real app to a <see cref="ShellInput"/>.
/// </summary>
public sealed class ShellInputHandlerTests {
    /// <summary>
    /// The width of the test window.
    /// </summary>
    private const double WindowWidth = 800;

    /// <summary>
    /// The height of the test window.
    /// </summary>
    private const double WindowHeight = 600;

    /// <summary>
    /// How many tabs the keys with Ctrl select by number.
    /// </summary>
    private const int NumberedTabCount = 9;

    /// <summary>
    /// The text typed into the search box before a shortcut.
    /// </summary>
    private const string TypedText = "a";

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
        Enumerable.Range(1, NumberedTabCount - 1).ToList().ForEach(_ => shown.Shell.NewTabCommand.Execute(null));
        List<ITabViewModel> tabs = [.. shown.Shell.Entries.Cast<ITabViewModel>()];
        Enumerable.Range(1, NumberedTabCount).Reverse().ToList().ForEach(number => {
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
        TestInput.PressTyping(shown.Window, Key.A, RawInputModifiers.None, TypedText);
        Assert.That(searchBox.Text, Is.EqualTo(TypedText));
        TestInput.PressTyping(shown.Window, Key.D1, RawInputModifiers.Control, "1");
        TestInput.PressTyping(shown.Window, Key.D9, RawInputModifiers.Control, "9");
        Assert.That(searchBox.Text, Is.EqualTo(TypedText));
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
        TextBox searchBox = shown.FocusSearchBox();
        List<bool> handledOnArrival = [];
        searchBox.AddHandler(InputElement.KeyDownEvent, (_, press) => handledOnArrival.Add(press.Handled),
            RoutingStrategies.Tunnel, handledEventsToo: true);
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
        TextBox searchBox = shown.FocusSearchBox();
        List<bool> handledOnArrival = [];
        searchBox.AddHandler(InputElement.KeyDownEvent, (_, press) => handledOnArrival.Add(press.Handled),
            RoutingStrategies.Tunnel, handledEventsToo: true);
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
    /// A shell from <see cref="TestShell.Create"/> whose input handler listens on a control in a test window.
    /// </summary>
    private sealed class ShownShell {
        /// <summary>
        /// Shows an empty control with an input handler for a new shell on English.
        /// </summary>
        public ShownShell() {
            Shell = TestShell.Create(ShellTestData.English(), ShellTestData.Version, BuildKind.Desktop).Shell;
            Host = new() { Background = Brushes.Transparent };
            _ = new ShellInputHandler(Host, new ShellInput(Shell, []));
            Window = TestWindows.Show(Host, WindowWidth, WindowHeight);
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