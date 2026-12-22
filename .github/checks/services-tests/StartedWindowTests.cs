using NUnit.Framework;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.Startup;
using PalworldRandomizer.Presentation.Storage;
using PalworldRandomizer.Presentation.Strip;

namespace ServicesTests;

/// <summary>
/// Tests of the app that the start builds, read with no UI: its window by walking the tree, and its shell input and
/// error report by what they change in that tree.
/// </summary>
public sealed class StartedWindowTests {
    /// <summary>
    /// The number of pop-up lists in the started window: the language list and the right-click lists of the back and
    /// forward buttons.
    /// </summary>
    private const int _popUpListCount = 3;

    /// <summary>
    /// A start with no settings files gives a window whose tree holds the tab strip with the language button, the New
    /// Tab page's content and, once a toast is raised, that toast.
    /// </summary>
    [Test]
    public void TheStartedWindowHoldsTheHeaderThePageAndAToast() {
        StartedApp started = Start();
        started.Toasts.Show(new("Saved", "The file was saved.", true));
        List<Element> elements = [.. Descendants(started.Window)];
        StripElement strip = elements.OfType<StripElement>().Single();
        ButtonElement languageButton = elements.OfType<ButtonElement>().Single(button =>
            Descendants(button).OfType<PictureElement>().Any(picture => picture.Role == ElementRole.Flag));
        ContainerElement pageColumn = elements.OfType<ContainerElement>()
            .Single(container => container.Role == ElementRole.PageColumn);
        ContainerElement toast = elements.OfType<ContainerElement>()
            .Single(container => container.Role == ElementRole.Toast);
        Assert.That(started.Window.Title, Is.EqualTo("Palworld Randomizer"));
        Assert.That(Descendants(strip), Does.Contain(languageButton));
        Assert.That(Descendants(pageColumn).OfType<TextBoxElement>().Single().Placeholder, Is.EqualTo("Search pages"));
        Assert.That(Descendants(toast).OfType<TextElement>().Select(text => text.Text),
            Is.EqualTo((List<string>)["Saved", "The file was saved.", "×"]));
    }

    /// <summary>
    /// The shell input of the started app takes Escape by closing the open pop-up list, for each list of the
    /// window's buttons, and leaves Escape untaken while no list is open.
    /// </summary>
    [Test]
    public void EscapeClosesEachOpenPopUpListOfTheStartedWindow() {
        StartedApp started = Start();
        List<PopUpListElement> lists = PopUpLists(started);
        Assert.That(lists, Has.Count.EqualTo(_popUpListCount));
        lists.ForEach(list => {
            list.Open();
            Assert.That(started.ShellInput.HandleKey(ShellKey.Escape, ShellKeyModifiers.None), Is.True);
            Assert.That(list.IsShown, Is.False);
        });
        Assert.That(started.ShellInput.HandleKey(ShellKey.Escape, ShellKeyModifiers.None), Is.False);
    }

    /// <summary>
    /// While the language list of the started window is open, Down and Tab move its focus to the next row and Up and
    /// Shift+Tab to the row before, round from the first row to the last. While it is closed, the shell input leaves
    /// those keys untaken.
    /// </summary>
    [Test]
    public void ArrowsAndTabMoveTheFocusInTheOpenLanguageList() {
        StartedApp started = Start();
        PopUpListElement list = PopUpLists(started).Single(candidate => candidate.Items.Count > 0);
        List<(ShellKey Key, ShellKeyModifiers Modifiers)> presses = [
            (ShellKey.Down, ShellKeyModifiers.None), (ShellKey.Tab, ShellKeyModifiers.None),
            (ShellKey.Up, ShellKeyModifiers.None), (ShellKey.Tab, ShellKeyModifiers.Shift),
            (ShellKey.Up, ShellKeyModifiers.None),
        ];
        Assert.That(presses.Select(press => started.ShellInput.HandleKey(press.Key, press.Modifiers)),
            Is.All.False);
        list.Open();
        List<int> rows = [.. presses.Select(press => {
            Assert.That(started.ShellInput.HandleKey(press.Key, press.Modifiers), Is.True);
            return list.FocusedRow;
        })];
        Assert.That(rows, Is.EqualTo((List<int>)[1, 2, 1, 0, list.Items.Count - 1]));
    }

    /// <summary>
    /// Ctrl+T handed to the started app's shell input adds a tab to the tab strip of the started window.
    /// </summary>
    [Test]
    public void TheShellInputActsOnTheStartedWindow() {
        StartedApp started = Start();
        ITabStrip strip = Descendants(started.Window).OfType<StripElement>().Single().Strip;
        int tabs = strip.Entries.Count(entry => entry.Kind == StripEntryKind.Tab);
        Assert.That(started.ShellInput.HandleKey(ShellKey.LetterT, ShellKeyModifiers.Control), Is.True);
        Assert.That(strip.Entries.Count(entry => entry.Kind == StripEntryKind.Tab), Is.EqualTo(tabs + 1));
    }

    /// <summary>
    /// The started window holds no window buttons by itself. For a host that hands its window in, it holds them, and a
    /// double-click on empty strip space maximizes that window.
    /// </summary>
    [Test]
    public void TheWindowOfAHostGetsItsButtonsAndTheDoubleClick() {
        Assert.That(WindowButtonRows(Start()), Is.Empty);
        RecordedWindow window = new();
        StartedApp started = Start(window);
        Assert.That(WindowButtonRows(started).Single().Children, Has.Count.EqualTo(3));
        ITabStrip strip = Descendants(started.Window).OfType<StripElement>().Single().Strip;
        strip.Press(PointerButton.Left, new(0, 0), 2);
        Assert.That(window.IsMaximized, Is.True);
    }

    /// <summary>
    /// An exception handed to the started app's error report shows its message in a toast of the started window.
    /// </summary>
    [Test]
    public void TheErrorReportShowsAToastInTheStartedWindow() {
        StartedApp started = Start();
        started.ErrorReport.Report(new InvalidOperationException("The test failed on purpose."));
        Assert.That(Descendants(started.Window).OfType<ContainerElement>()
            .Where(container => container.Role == ElementRole.Toast)
            .SelectMany(toast => Descendants(toast).OfType<TextElement>())
            .Select(text => text.Text), Does.Contain("The test failed on purpose."));
    }

    /// <summary>
    /// Starts the app with no settings files, an error log that drops each entry and the window of the host, if any.
    /// </summary>
    private static StartedApp Start(IHostWindow? window = null) =>
        new AppStart().Start(new EmptySettingsStorage(), new IgnoredErrorLog(), window);

    /// <summary>
    /// The containers of window buttons in the window of <paramref name="started"/>.
    /// </summary>
    private static List<ContainerElement> WindowButtonRows(StartedApp started) => [.. Descendants(started.Window)
        .OfType<ContainerElement>().Where(static container => container.Role == ElementRole.WindowButtons)];

    /// <summary>
    /// The pop-up lists of the buttons in the window of <paramref name="started"/>.
    /// </summary>
    private static List<PopUpListElement> PopUpLists(StartedApp started) => [.. Descendants(started.Window)
        .OfType<ButtonElement>().Select(static button => button.PopUp).OfType<PopUpListElement>()];

    /// <summary>
    /// <paramref name="element"/> and every element below it, each before the elements below it. The walk goes
    /// through the content of windows and buttons, the children of containers and the leading and trailing elements of
    /// strips.
    /// </summary>
    private static IEnumerable<Element> Descendants(Element element) =>
        Children(element).SelectMany(Descendants).Prepend(element);

    /// <summary>
    /// The elements right below <paramref name="element"/>.
    /// </summary>
    private static IEnumerable<Element> Children(Element element) => element switch {
        WindowElement window => [window.Content],
        ContainerElement container => container.Children,
        StripElement strip => [strip.Leading, strip.Trailing],
        ButtonElement button => [button.Content],
        _ => [],
    };

    /// <summary>
    /// A settings storage in which no settings file was ever written.
    /// </summary>
    private sealed class EmptySettingsStorage : ISettingsStorage {
        /// <inheritdoc/>
        public string? Read(string name) => null;

        /// <inheritdoc/>
        public void Write(string name, string text) { }
    }

    /// <summary>
    /// An error log that drops each entry.
    /// </summary>
    private sealed class IgnoredErrorLog : IErrorLog {
        /// <inheritdoc/>
        public void Append(string entry) { }
    }
}