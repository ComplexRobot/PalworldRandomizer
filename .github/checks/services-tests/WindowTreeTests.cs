using NUnit.Framework;
using PalworldRandomizer.Core.Localization;
using PalworldRandomizer.Core.Notifications;
using PalworldRandomizer.Core.Settings;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Elements.Tree;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.Symbols;
using PalworldRandomizer.Presentation.ToastDisplay;
using PalworldRandomizer.Presentation.ViewModels;

namespace ServicesTests;

/// <summary>
/// Tests of the window's tree around the header and the pages, read with no UI: what it shows for a known state, a
/// change it announces and the input it hands to the history. Each test runs on an instance of its own.
/// </summary>
[FixtureLifeCycle(LifeCycle.InstancePerTestCase)]
public sealed class WindowTreeTests {
    /// <summary>
    /// English texts for the tests.
    /// </summary>
    private const string _english = "WindowTitle: Palworld Randomizer\nNewTabPageName: New Tab\n"
        + "SettingsPageName: Settings\nDesktopBuild: Desktop\nMinimizeButtonName: Minimize\n"
        + "MaximizeButtonName: Maximize\nCloseWindowButtonName: Close\nBackButtonName: Back\n"
        + "ForwardButtonName: Forward\nCloseToastButtonName: Close notification\n";

    /// <summary>
    /// The code of German.
    /// </summary>
    private const string _germanCode = "de";

    /// <summary>
    /// The names of the window's buttons and of the tree's own buttons in German for the tests.
    /// </summary>
    private const string _german = "MinimizeButtonName: Minimieren\nMaximizeButtonName: Maximieren\n"
        + "CloseWindowButtonName: Schließen\nBackButtonName: Zurück\nForwardButtonName: Vor\n"
        + "CloseToastButtonName: Meldung schließen\n";

    /// <summary>
    /// The version of the build in the tests, with build metadata after the plus sign.
    /// </summary>
    private const string _version = "1.2.3+abc";

    /// <summary>
    /// The settings that select the language.
    /// </summary>
    private readonly SetupSettings _settings = new();

    /// <summary>
    /// The symbol characters that the tree takes its symbols from.
    /// </summary>
    private readonly SymbolCharacters _symbols = new();

    /// <summary>
    /// The header that the tree puts at the top.
    /// </summary>
    private readonly TextElement _header = new() { Text = "Header" };

    /// <summary>
    /// The toasts that the tree lays over the page.
    /// </summary>
    private readonly ToastList _toasts = new(new Notifier());

    /// <summary>
    /// The settings that hold the selected language.
    /// </summary>
    private readonly SetupSettings _settings = new();

    /// <summary>
    /// The shell whose tree is tested, on a New Tab page in English.
    /// </summary>
    private readonly ShellViewModel _shell;

    /// <summary>
    /// The tree under test, whose page elements are texts that hold the title of their page.
    /// </summary>
    private readonly WindowTree _tree;

    /// <summary>
    /// Builds the shell and its tree on the test texts, in English.
    /// </summary>
    public WindowTreeTests() {
        LocalizedTexts texts = new(new Texts(_settings,
            new Dictionary<string, string> { ["en"] = _english, [_germanCode] = _german }));
        _shell = new(texts, new LanguageSelectorViewModel(_settings, new LanguageList()), TimeProvider.System,
            _version, BuildKind.Desktop);
        _tree = new(_shell, _toasts, texts, _symbols, _header, page => new TextElement { Text = page.Title });
    }

    /// <summary>
    /// The window names its buttons in the selected language.
    /// </summary>
    [Test]
    public void TheNamesOfTheWindowButtonsFollowTheLanguage() {
        Assert.That(ButtonNames(), Is.EqualTo((List<string>)["Minimize", "Maximize", "Close"]));
        _settings.Language = "de";
        Assert.That(ButtonNames(), Is.EqualTo((List<string>)["Minimieren", "Maximieren", "Schließen"]));
    }

    /// <summary>
    /// A new shell with one toast shows the window's title, the header, the title row, no history buttons, the New
    /// Tab page, the toast and the status bar, in that order.
    /// </summary>
    [Test]
    public void TheTreeShowsTheStartState() {
        _toasts.Show(new("Saved", "The file was saved.", true));
        Assert.That(_tree.Window.Title, Is.EqualTo("Palworld Randomizer"));
        Assert.That(Content().Children[0], Is.SameAs(_header));
        Assert.That(Content().Children[3].Role, Is.EqualTo(ElementRole.StatusBar));
        Assert.That(TitleRow().Role, Is.EqualTo(ElementRole.TitleRow));
        Assert.That(((SymbolElement)TitleRow().Children[0]).Character, Is.EqualTo(_symbols.Grid));
        Assert.That(TitleRow().Children.Skip(1).Cast<TextElement>().Select(text => text.Text),
            Is.EqualTo((List<string>)["New Tab", "1.2.3", "Desktop"]));
        Assert.That(HistoryButtons().IsShown, Is.False);
        Assert.That(PageText().Text, Is.EqualTo("New Tab"));
        Assert.That(ToastTexts(), Is.EqualTo((List<string>)["Saved", "The file was saved."]));
    }

    /// <summary>
    /// Selecting another tab announces the new title once and puts that tab's page into the page slot.
    /// </summary>
    [Test]
    public void ASelectedTabIsAnnounced() {
        var title = (TextElement)TitleRow().Children[1];
        int changes = 0;
        title.Changed += (_, _) => changes++;
        _shell.OpenSettingsCommand.Execute(null);
        Assert.That(title.Text, Is.EqualTo("Settings"));
        Assert.That(changes, Is.EqualTo(1));
        Assert.That(PageText().Text, Is.EqualTo("Settings"));
    }

    /// <summary>
    /// With a second entry in the history, the buttons show, and activating the back button makes the first entry
    /// current.
    /// </summary>
    [Test]
    public void TheBackButtonGoesBack() {
        INavigationHistory history = _shell.SelectedTab.Page.History;
        HistoryEntry first = history.Current;
        history.Add(new("Second"));
        Assert.That(HistoryButtons().IsShown, Is.True);
        Assert.That(BackButton().IsEnabled, Is.True);
        BackButton().Activate();
        Assert.That(history.Current, Is.SameAs(first));
        Assert.That(BackButton().IsEnabled, Is.False);
    }

    /// <summary>
    /// A request for the back button's context opens the list of the entries behind, and a pick makes that entry
    /// current.
    /// </summary>
    [Test]
    public void APickFromTheListMakesTheEntryCurrent() {
        INavigationHistory history = _shell.SelectedTab.Page.History;
        HistoryEntry first = history.Current;
        history.Add(new("Second"));
        history.Add(new("Third"));
        BackButton().RequestContext();
        PopUpListElement list = BackButton().PopUp!;
        Assert.That(list.IsShown, Is.True);
        Assert.That(list.Items.Cast<TextElement>().Select(text => text.Text),
            Is.EqualTo((List<string>)["Second", "New Tab"]));
        list.Pick(1);
        Assert.That(history.Current, Is.SameAs(first));
    }

    /// <summary>
    /// The list of each history button lines up with the left edge of its button.
    /// </summary>
    [Test]
    public void EachHistoryListLinesUpWithTheLeftEdge() =>
        Assert.That(HistoryButtons().Children.Cast<ButtonElement>().Select(static button => button.PopUp!.Alignment),
            Is.EqualTo((List<PopUpAlignment>)[PopUpAlignment.Left, PopUpAlignment.Left]));

    /// <summary>
    /// The history buttons and the close button of a toast have a name in the selected language, which follows another
    /// language on the same elements, and a toast that comes later gets its name in that language.
    /// </summary>
    [Test]
    public void TheNamesOfTheButtonsFollowTheLanguage() {
        _toasts.Show(new("Saved", "The file was saved.", true));
        List<ButtonElement> named = [.. HistoryButtons().Children.Cast<ButtonElement>(), .. ToastCloseButtons()];
        Assert.That(named.Select(static button => button.AccessibleName),
            Is.EqualTo((List<string>)["Back", "Forward", "Close notification"]));
        _settings.Language = _germanCode;
        Assert.That(named.Select(static button => button.AccessibleName),
            Is.EqualTo((List<string>)["Zurück", "Vor", "Meldung schließen"]));
        _toasts.Show(new("Loaded", "The file was loaded.", true));
        Assert.That(ToastCloseButtons().Select(static button => button.AccessibleName),
            Is.EqualTo((List<string>)["Meldung schließen", "Meldung schließen"]));
    }

    /// <summary>
    /// The window's content: the header, the title row, the page area and the status bar.
    /// </summary>
    private ContainerElement Content() => (ContainerElement)_tree.Window.Content;

    /// <summary>
    /// The names of the window's buttons: minimize, maximize and close.
    /// </summary>
    private List<string> ButtonNames() =>
        [_tree.Window.MinimizeButtonName, _tree.Window.MaximizeButtonName, _tree.Window.CloseButtonName];

    /// <summary>
    /// The title row.
    /// </summary>
    private ContainerElement TitleRow() => (ContainerElement)Content().Children[1];

    /// <summary>
    /// The page area: the history buttons above the page slot, and the toast stack.
    /// </summary>
    private ContainerElement PageArea() => (ContainerElement)Content().Children[2];

    /// <summary>
    /// The history buttons above the page slot.
    /// </summary>
    private ContainerElement HistoryButtons() =>
        (ContainerElement)((ContainerElement)PageArea().Children[0]).Children[0];

    /// <summary>
    /// The back button.
    /// </summary>
    private ButtonElement BackButton() => (ButtonElement)HistoryButtons().Children[0];

    /// <summary>
    /// The element of the shown page, a text that holds the page's title.
    /// </summary>
    private TextElement PageText() =>
        (TextElement)((ContainerElement)((ContainerElement)PageArea().Children[0]).Children[1]).Children[0];

    /// <summary>
    /// The close button of each toast in the toast stack, in their order.
    /// </summary>
    private List<ButtonElement> ToastCloseButtons() => [.. ((ContainerElement)PageArea().Children[1]).Children
        .Cast<ContainerElement>().Select(toast => (ButtonElement)toast.Children[1])];

    /// <summary>
    /// The title and text of each toast in the toast stack, in their order.
    /// </summary>
    private List<string> ToastTexts() => [.. ((ContainerElement)PageArea().Children[1]).Children
        .Cast<ContainerElement>()
        .SelectMany(toast => ((ContainerElement)toast.Children[0]).Children.Cast<TextElement>())
        .Select(text => text.Text)];
}