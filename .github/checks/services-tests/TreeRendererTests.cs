using NUnit.Framework;
using PalworldRandomizer.Core.Localization;
using PalworldRandomizer.Core.Notifications;
using PalworldRandomizer.Core.Settings;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Elements.Tree;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.Strip;
using PalworldRandomizer.Presentation.Symbols;
using PalworldRandomizer.Presentation.ToastDisplay;
using PalworldRandomizer.Presentation.ViewModels;

namespace ServicesTests;

/// <summary>
/// Tests of the drawing of the window's tree with a fake framework that records what it is asked to make and set.
/// </summary>
public sealed class TreeRendererTests {
    /// <summary>
    /// The version that the shell of the strip test shows.
    /// </summary>
    private const string _version = "1.2.3-test";

    /// <summary>
    /// Each element is made once, by its kind and in its role, and a button with a pop-up list comes with the list's
    /// row, the pop-up and the container that holds the button and the pop-up.
    /// </summary>
    [Test]
    public void EachElementIsMadeOnceByItsKind() {
        FakeDrawing drawing = new();
        PopUpListElement list = new(static _ => { }) { Items = [new TextElement()] };
        WindowElement window = new() {
            Content = new ContainerElement {
                Role = ElementRole.Toolbar,
                Children = [
                    new TextElement { Role = ElementRole.Caption },
                    new SymbolElement(),
                    new PictureElement(),
                    new ButtonElement(static () => { }) { Content = new TextElement(), PopUp = list },
                    new TextBoxElement(static _ => { }),
                ],
            },
        };
        _ = new TreeRenderer<Drawn>(drawing).Draw(window);
        Assert.That(drawing.Made.Select(static drawn => drawn.Kind), Is.EqualTo((List<string>)[
            "container Toolbar", "text Caption", "symbol Plain", "picture Plain", "text Plain", "button Plain",
            "pop-up list Plain", "text Plain", "row", "pop-up", "container Plain", "text box Plain", "window",
        ]));
    }

    /// <summary>
    /// A change of each value of an element reaches what was drawn for it.
    /// </summary>
    [Test]
    public void EachChangeOfAValueReachesTheDrawnObject() {
        TreeRenderer<Drawn> renderer = new(new FakeDrawing());
        TextElement text = new();
        SymbolElement symbol = new();
        PictureElement picture = new();
        TextBoxElement box = new(static _ => { });
        WindowElement window = new() { Content = new TextElement() };
        List<Element> elements = [text, symbol, picture, box, window];
        List<Drawn> drawn = [.. elements.Select(renderer.Draw)];
        text.Text = "Hello";
        symbol.Character = "+";
        picture.Name = "Flags/de.png";
        box.Text = "pal";
        box.Placeholder = "Search pages";
        window.Title = "Palworld Randomizer";
        text.IsShown = false;
        symbol.IsEnabled = false;
        Assert.That(drawn.Select(static each => each.Value), Is.EqualTo((List<string>)[
            "Hello", "+", "Flags/de.png", "pal", "Palworld Randomizer",
        ]));
        Assert.That(drawn[3].Placeholder, Is.EqualTo("Search pages"));
        Assert.That(drawn.Select(static each => (each.IsShown, each.IsEnabled)), Is.EqualTo((List<(bool, bool)>)[
            (false, true), (true, false), (true, true), (true, true), (true, true),
        ]));
    }

    /// <summary>
    /// The accessible name of a button with a pop-up list reaches the button and not the container around the two, and
    /// a new name follows. An element without an accessible name sets none.
    /// </summary>
    [Test]
    public void AnAccessibleNameReachesTheButtonItself() {
        FakeDrawing drawing = new();
        ButtonElement button = new(static () => { }) {
            Content = new TextElement(),
            PopUp = new(static _ => { }),
            AccessibleName = "Language",
        };
        _ = new TreeRenderer<Drawn>(drawing).Draw(button);
        Drawn drawn = drawing.Made.Single(static made => made.Kind == "button Plain");
        Assert.That(drawn.AccessibleName, Is.EqualTo("Language"));
        button.AccessibleName = "Sprache";
        Assert.That(drawn.AccessibleName, Is.EqualTo("Sprache"));
        Assert.That(drawing.Made.Where(static made => made.AccessibleName is { }), Is.EqualTo((List<Drawn>)[drawn]));
    }

    /// <summary>
    /// A child that stays in a container keeps what was drawn for it, a new child is drawn, a child that left is
    /// removed, and a child that fills is put in as filling.
    /// </summary>
    [Test]
    public void AContainerKeepsAddsAndRemovesItsDrawnChildren() {
        FakeDrawing drawing = new();
        TextElement first = new();
        TextElement second = new();
        TextElement third = new() { Fills = true };
        ContainerElement container = new() { Children = [first, second] };
        Drawn drawn = new TreeRenderer<Drawn>(drawing).Draw(container);
        Drawn secondDrawn = drawn.Children[1];
        container.Children = [second, third];
        Assert.That(drawn.Children[0], Is.SameAs(secondDrawn));
        Assert.That(drawn.Children, Has.Count.EqualTo(2));
        Assert.That(drawn.FillingChildren, Is.EqualTo((List<Drawn>)[drawn.Children[1]]));
        Assert.That(drawing.Made, Has.Count.EqualTo(4));
    }

    /// <summary>
    /// A click on a drawn button activates the button, and a context request asks for its context.
    /// </summary>
    [Test]
    public void AClickAndAContextRequestRunTheButtonsActions() {
        List<string> runs = [];
        ButtonElement button = new(() => runs.Add("activate"), () => runs.Add("context")) {
            Content = new TextElement(),
        };
        Drawn drawn = new TreeRenderer<Drawn>(new FakeDrawing()).Draw(button);
        drawn.Click();
        drawn.ContextRequest();
        Assert.That(runs, Is.EqualTo((List<string>)["activate", "context"]));
    }

    /// <summary>
    /// A button that activates on press is made to be clicked on the press, and any other button on the release.
    /// </summary>
    [Test]
    public void AButtonIsClickedOnThePressOnlyWhenItActivatesOnPress() {
        TreeRenderer<Drawn> renderer = new(new FakeDrawing());
        Drawn onPress = renderer.Draw(new ButtonElement(static () => { }) {
            Content = new TextElement(),
            ActivatesOnPress = true,
        });
        Drawn onRelease = renderer.Draw(new ButtonElement(static () => { }) { Content = new TextElement() });
        Assert.That(onPress.ActivatesOnPress, Is.True);
        Assert.That(onRelease.ActivatesOnPress, Is.False);
    }

    /// <summary>
    /// An edit in a drawn text box reaches the box once, and drawing the box edits nothing.
    /// </summary>
    [Test]
    public void AnEditReachesTheBox() {
        List<string> edits = [];
        TextBoxElement box = new(edits.Add);
        Drawn drawn = new TreeRenderer<Drawn>(new FakeDrawing()).Draw(box);
        drawn.Edit("pal");
        Assert.That(box.Text, Is.EqualTo("pal"));
        Assert.That(edits, Is.EqualTo((List<string>)["pal"]));
    }

    /// <summary>
    /// A button's pop-up is open while its list is shown, and the list stops being shown when the pop-up closes.
    /// </summary>
    [Test]
    public void APopUpIsOpenWhileItsListIsShown() {
        FakeDrawing drawing = new();
        PopUpListElement list = new(static _ => { });
        _ = new TreeRenderer<Drawn>(drawing).Draw(new ButtonElement(static () => { }) {
            Content = new TextElement(),
            PopUp = list,
        });
        Drawn popUp = drawing.Made.Single(static drawn => drawn.Kind == "pop-up");
        Assert.That(popUp.IsOpen, Is.False);
        list.IsShown = true;
        Assert.That(popUp.IsOpen, Is.True);
        popUp.Closed();
        Assert.That(list.IsShown, Is.False);
    }

    /// <summary>
    /// A click on a row of a pop-up list picks the item at the row's index.
    /// </summary>
    [Test]
    public void AClickOnARowPicksItsItem() {
        List<int> picks = [];
        PopUpListElement list = new(picks.Add) { Items = [new TextElement(), new TextElement()] };
        Drawn drawn = new TreeRenderer<Drawn>(new FakeDrawing()).Draw(list);
        drawn.Children[1].Click();
        Assert.That(picks, Is.EqualTo((List<int>)[1]));
    }

    /// <summary>
    /// Opening a list moves the keyboard focus to its first row, and each move of the list's focus moves it to that
    /// row, round from the first row to the last and back.
    /// </summary>
    [Test]
    public void TheFocusFollowsTheFocusedRowOfAList() {
        FakeDrawing drawing = new();
        PopUpListElement list = new(static _ => { }) {
            Items = [new TextElement(), new TextElement(), new TextElement()],
        };
        _ = new TreeRenderer<Drawn>(drawing).Draw(new ButtonElement(static () => { }) {
            Content = new TextElement(),
            PopUp = list,
        });
        List<Drawn> rows = [.. drawing.Made.Where(static drawn => drawn.Kind == "row")];
        list.Open();
        list.FocusPreviousRow();
        list.FocusNextRow();
        list.FocusNextRow();
        Assert.That(drawing.Focused, Is.EqualTo((List<Drawn>)[rows[0], rows[2], rows[0], rows[1]]));
    }

    /// <summary>
    /// Closing a list or picking an item of it moves the keyboard focus back to its button, and a pop-up that closes
    /// for another reason, such as a click outside it, leaves the focus alone.
    /// </summary>
    [Test]
    public void ClosingOrPickingGivesTheFocusBackToTheButton() {
        FakeDrawing drawing = new();
        List<int> picks = [];
        PopUpListElement list = new(picks.Add) { Items = [new TextElement(), new TextElement()] };
        _ = new TreeRenderer<Drawn>(drawing).Draw(new ButtonElement(static () => { }) {
            Content = new TextElement(),
            PopUp = list,
        });
        Drawn button = drawing.Made.Single(static drawn => drawn.Kind.StartsWith("button", StringComparison.Ordinal));
        Drawn popUp = drawing.Made.Single(static drawn => drawn.Kind == "pop-up");
        list.Open();
        list.Close();
        Assert.That((drawing.Focused[^1], popUp.IsOpen), Is.EqualTo((button, false)));
        list.Open();
        list.Pick(1);
        Assert.That((drawing.Focused[^1], popUp.IsOpen, picks.Single()), Is.EqualTo((button, false, 1)));
        list.Open();
        int focusMoves = drawing.Focused.Count;
        popUp.Closed();
        Assert.That((drawing.Focused.Count, list.IsShown), Is.EqualTo((focusMoves, false)));
    }

    /// <summary>
    /// A button's pop-up is made to line up with the edge of the button that its list names, and with the left edge
    /// when the list names none.
    /// </summary>
    [Test]
    public void APopUpLinesUpWithTheEdgeThatItsListNames() {
        Assert.That(DrawnAlignment(new(static _ => { })), Is.EqualTo(PopUpAlignment.Left));
        Assert.That(DrawnAlignment(new(static _ => { }) { Alignment = PopUpAlignment.Left }),
            Is.EqualTo(PopUpAlignment.Left));
        Assert.That(DrawnAlignment(new(static _ => { }) { Alignment = PopUpAlignment.Right }),
            Is.EqualTo(PopUpAlignment.Right));
    }

    /// <summary>
    /// The tab strip is made with the renderer's drawing, which draws the elements at the strip's two ends.
    /// </summary>
    [Test]
    public void AStripIsMadeWithTheRenderersDrawing() {
        Drawn drawn = new TreeRenderer<Drawn>(new FakeDrawing()).Draw(NewStrip().Strip);
        Assert.That(drawn.Kind, Is.EqualTo("strip"));
        Assert.That(drawn.Children.Select(static child => child.Kind),
            Is.EqualTo((List<string>)["picture AppIcon", "container Toolbar"]));
    }

    /// <summary>
    /// The strip is given one drawn entry for each of its entries, in its order with the plus last, and each drawn
    /// entry shows the drawn content of its entry.
    /// </summary>
    [Test]
    public void AStripIsGivenADrawnEntryForEachEntryInItsOrder() {
        (ShellViewModel shell, StripElement strip) = NewStrip();
        shell.NewTabCommand.Execute(null);
        Drawn drawn = new TreeRenderer<Drawn>(new FakeDrawing()).Draw(strip);
        IReadOnlyList<Drawn> entries = drawn.EntriesPutIn.Single();
        Assert.That(entries, Has.Count.EqualTo(strip.Strip.Entries.Count));
        Assert.That(entries.Select(static entry => entry.Kind), Has.All.EqualTo("strip entry"));
        Assert.That(entries.Select(static entry => entry.Children.Single().Kind),
            Is.EqualTo((List<string>)["container Plain", "container Plain", "symbol StripButton"]));
        Assert.That(entries[^1].Children.Single().Value, Is.EqualTo(new SymbolCharacters().Add));
    }

    /// <summary>
    /// An entry that stays in the strip keeps its drawn entry when the strip moves it, and when a tab is added or
    /// closed, and only the entries that are new to the strip are drawn.
    /// </summary>
    [Test]
    public void AnEntryKeepsItsDrawnEntryWhileItStaysInTheStrip() {
        (ShellViewModel shell, StripElement strip) = NewStrip();
        shell.NewTabCommand.Execute(null);
        FakeDrawing drawing = new();
        Drawn drawn = new TreeRenderer<Drawn>(drawing).Draw(strip);
        List<Drawn> first = [.. drawn.EntriesPutIn[^1]];
        shell.MoveTab((ITabViewModel)shell.Entries[1], 0);
        Assert.That(drawn.EntriesPutIn[^1], Is.EqualTo((List<Drawn>)[first[1], first[0], first[2]]));
        shell.NewTabCommand.Execute(null);
        shell.CloseTabCommand.Execute((ITabViewModel)shell.Entries[0]);
        IReadOnlyList<Drawn> last = drawn.EntriesPutIn[^1];
        Assert.That(last, Has.Count.EqualTo(4));
        Assert.That(last[0], Is.Not.SameAs(first[1]));
        Assert.That((List<Drawn>)[last[1], last[3]], Is.EqualTo((List<Drawn>)[first[0], first[2]]));
        Assert.That(drawing.Made.Count(static made => made.Kind == "strip entry"), Is.EqualTo(5));
    }

    /// <summary>
    /// Only the drawn entry of the selected tab is marked, and a change of the selected tab moves the mark without
    /// giving the strip its entries again.
    /// </summary>
    [Test]
    public void OnlyTheSelectedTabsDrawnEntryIsMarked() {
        (ShellViewModel shell, StripElement strip) = NewStrip();
        shell.NewTabCommand.Execute(null);
        Drawn drawn = new TreeRenderer<Drawn>(new FakeDrawing()).Draw(strip);
        IReadOnlyList<Drawn> entries = drawn.EntriesPutIn.Single();
        Assert.That(entries.Select(static entry => entry.IsSelected), Is.EqualTo((List<bool>)[false, true, false]));
        shell.SelectedTab = (ITabViewModel)shell.Entries[0];
        Assert.That(entries.Select(static entry => entry.IsSelected), Is.EqualTo((List<bool>)[true, false, false]));
        Assert.That(drawn.EntriesPutIn, Has.Count.EqualTo(1));
    }

    /// <summary>
    /// Choosing a drawn entry chooses the entry it was drawn for, also after a tab was added before the plus: the plus
    /// adds and selects one tab and a tab's entry selects its tab. The drawn entry of a closed tab chooses nothing.
    /// </summary>
    [Test]
    public void ChoosingADrawnEntryChoosesItsEntry() {
        (ShellViewModel shell, StripElement strip) = NewStrip();
        ITabViewModel first = shell.SelectedTab;
        Drawn drawn = new TreeRenderer<Drawn>(new FakeDrawing()).Draw(strip);
        IReadOnlyList<Drawn> entries = drawn.EntriesPutIn[^1];
        entries[1].Click();
        ITabViewModel second = shell.SelectedTab;
        Assert.That(shell.Entries, Is.EqualTo((List<object>)[first, second]));
        entries[0].Click();
        Assert.That(shell.SelectedTab, Is.SameAs(first));
        entries[1].Click();
        ITabViewModel third = shell.SelectedTab;
        Assert.That(shell.Entries, Is.EqualTo((List<object>)[first, second, third]));
        shell.CloseTabCommand.Execute(first);
        entries[0].Click();
        Assert.That(shell.SelectedTab, Is.SameAs(third));
    }

    /// <summary>
    /// A new English desktop shell on the system clock, with the one tab it starts with, and the tab strip of its
    /// header.
    /// </summary>
    private static (ShellViewModel Shell, StripElement Strip) NewStrip() {
        SetupSettings settings = new();
        LocalizedTexts texts = new(new Texts(settings, LocaleFiles.Read()));
        ShellViewModel shell = new(texts, new LanguageSelectorViewModel(settings, new LanguageList()),
            TimeProvider.System, _version, BuildKind.Desktop);
        return (shell, new HeaderTree(shell, texts, new SymbolCharacters()).Strip);
    }

    /// <summary>
    /// An element that leaves its container and comes back gets the object drawn for it before, and drawing an element
    /// again gives the same object and makes nothing.
    /// </summary>
    [Test]
    public void AnElementDrawnAgainGetsItsDrawnObjectBack() {
        FakeDrawing drawing = new();
        TreeRenderer<Drawn> renderer = new(drawing);
        TextElement text = new();
        ContainerElement container = new() { Children = [text] };
        Drawn drawn = renderer.Draw(container);
        Drawn textDrawn = drawn.Children[0];
        container.Children = [];
        container.Children = [text];
        Assert.That(drawn.Children[0], Is.SameAs(textDrawn));
        Assert.That(renderer.Draw(container), Is.SameAs(drawn));
        Assert.That(drawing.Made, Has.Count.EqualTo(2));
    }

    /// <summary>
    /// Switching back and forth between two tabs draws nothing new, and an edit of the New Tab page's search after
    /// the switches draws as many page buttons as before them.
    /// </summary>
    [Test]
    public void ATabThatComesBackShowsItsPageAsDrawnBefore() {
        (ShellViewModel shell, _, FakeDrawing drawing) = DrawnApp();
        ITabViewModel newTab = shell.SelectedTab;
        var page = (INewTabPageViewModel)newTab.Page;
        int buttonsPerEdit = PageButtonsMadeByAnEdit(page, drawing);
        shell.OpenSettingsCommand.Execute(null);
        ITabViewModel settingsTab = shell.SelectedTab;
        shell.SelectedTab = newTab;
        int madeBefore = drawing.Made.Count;

        for (int round = 0; round < 10; round++) {
            shell.SelectedTab = settingsTab;
            shell.SelectedTab = newTab;
        }

        Assert.That(drawing.Made, Has.Count.EqualTo(madeBefore));
        Assert.That(PageButtonsMadeByAnEdit(page, drawing), Is.EqualTo(buttonsPerEdit));
    }

    /// <summary>
    /// A toast keeps what was drawn for it while other toasts come and go.
    /// </summary>
    [Test]
    public void AToastKeepsItsDrawnObjectWhileOthersComeAndGo() {
        (_, ToastList toasts, FakeDrawing drawing) = DrawnApp();
        Toast first = new("First", "The first toast.", true);
        Toast second = new("Second", "The second toast.", true);
        toasts.Show(first);
        toasts.Show(second);
        toasts.Close(first);
        Assert.That(drawing.Made.Count(static drawn => drawn.Kind == "container Toast"), Is.EqualTo(2));
    }

    /// <summary>
    /// A shell in the app's own texts with its window's tree drawn by a fake framework, and the toasts that the tree
    /// lays over the page.
    /// </summary>
    private static (ShellViewModel Shell, ToastList Toasts, FakeDrawing Drawing) DrawnApp() {
        SetupSettings settings = new();
        LocalizedTexts texts = new(new Texts(settings, LocaleFiles.Read()));
        ShellViewModel shell = new(texts, new LanguageSelectorViewModel(settings, new LanguageList()),
            TimeProvider.System, _version, BuildKind.Desktop);
        SymbolCharacters symbols = new();
        ToastList toasts = new(new Notifier());
        WindowTree tree = new(shell, toasts, texts, symbols, new TextElement(),
            new PageTree(texts, symbols).ElementOf);
        FakeDrawing drawing = new();
        _ = new TreeRenderer<Drawn>(drawing).Draw(tree.Window);
        return (shell, toasts, drawing);
    }

    /// <summary>
    /// How many large buttons <paramref name="drawing"/> makes when the search of <paramref name="page"/> goes from
    /// a letter back to empty.
    /// </summary>
    private static int PageButtonsMadeByAnEdit(INewTabPageViewModel page, FakeDrawing drawing) {
        page.SearchText = "s";
        int before = drawing.Made.Count(static drawn => drawn.Kind == "button LargeButton");
        page.SearchText = "";
        return drawing.Made.Count(static drawn => drawn.Kind == "button LargeButton") - before;
    }

    /// <summary>
    /// The edge of its button that the pop-up of a drawn button with <paramref name="list"/> was made to line up with.
    /// </summary>
    private static PopUpAlignment DrawnAlignment(PopUpListElement list) {
        FakeDrawing drawing = new();
        _ = new TreeRenderer<Drawn>(drawing).Draw(new ButtonElement(static () => { }) {
            Content = new TextElement(),
            PopUp = list,
        });
        return drawing.Made.Single(static drawn => drawn.Kind == "pop-up").Alignment;
    }

    /// <summary>
    /// What the fake framework drew: the kind and role it was made as, and what it was last set to and handed.
    /// </summary>
    /// <param name="kind">The kind it was made as, with the role when it was made in one.</param>
    private sealed class Drawn(string kind) {
        /// <summary>
        /// The kind it was made as, with the role when it was made in one.
        /// </summary>
        public string Kind { get; } = kind;

        /// <summary>
        /// The drawn objects put into it, or the content it was made with.
        /// </summary>
        public IReadOnlyList<Drawn> Children { get; set; } = [];

        /// <summary>
        /// The children that were put into it as filling.
        /// </summary>
        public IReadOnlyList<Drawn> FillingChildren { get; set; } = [];

        /// <summary>
        /// The text, character, picture name, text box text or title it was last set to.
        /// </summary>
        public string Value { get; set; } = "";

        /// <summary>
        /// The placeholder it was last set to.
        /// </summary>
        public string Placeholder { get; set; } = "";

        /// <summary>
        /// The accessible name it was last set to, or null before the first.
        /// </summary>
        public string? AccessibleName { get; set; }

        /// <summary>
        /// Whether it was last shown.
        /// </summary>
        public bool IsShown { get; set; }

        /// <summary>
        /// Whether it was last enabled.
        /// </summary>
        public bool IsEnabled { get; set; }

        /// <summary>
        /// Whether it was last opened.
        /// </summary>
        public bool IsOpen { get; set; }

        /// <summary>
        /// Whether it was last marked as the entry of the selected tab.
        /// </summary>
        public bool IsSelected { get; set; }

        /// <summary>
        /// The drawn entries put into it each time, in the order they were put in.
        /// </summary>
        public List<IReadOnlyList<Drawn>> EntriesPutIn { get; } = [];

        /// <summary>
        /// Whether it was made to be clicked on the press instead of on the release.
        /// </summary>
        public bool ActivatesOnPress { get; set; }

        /// <summary>
        /// The edge of its button that it was made to line up with.
        /// </summary>
        public PopUpAlignment Alignment { get; set; }

        /// <summary>
        /// What a click runs, or for a strip entry a choice without the pointer.
        /// </summary>
        public Action Click { get; set; } = static () => { };

        /// <summary>
        /// What a context request runs.
        /// </summary>
        public Action ContextRequest { get; set; } = static () => { };

        /// <summary>
        /// What an edit runs with the new text.
        /// </summary>
        public Action<string> Edit { get; set; } = static _ => { };

        /// <summary>
        /// What its closing runs.
        /// </summary>
        public Action Closed { get; set; } = static () => { };
    }

    /// <summary>
    /// A framework that makes a <see cref="Drawn"/> for each request, records each one it made and runs work at once.
    /// </summary>
    private sealed class FakeDrawing : IFrameworkDrawing<Drawn> {
        /// <summary>
        /// Each drawn object it made, in the order it made them.
        /// </summary>
        public List<Drawn> Made { get; } = [];

        /// <summary>
        /// Each drawn object it moved the keyboard focus to, in the order of the moves.
        /// </summary>
        public List<Drawn> Focused { get; } = [];

        /// <inheritdoc/>
        public Drawn MakeWindow(Drawn content) => Make("window", content);

        /// <inheritdoc/>
        public Drawn MakeContainer(ElementRole role, ContainerDirection direction, bool scrolls) =>
            Make($"container {role}");

        /// <inheritdoc/>
        public Drawn MakeText(ElementRole role) => Make($"text {role}");

        /// <inheritdoc/>
        public Drawn MakeSymbol(ElementRole role) => Make($"symbol {role}");

        /// <inheritdoc/>
        public Drawn MakePicture(ElementRole role) => Make($"picture {role}");

        /// <inheritdoc/>
        public Drawn MakeButton(ElementRole role, Drawn content, bool activatesOnPress) {
            Drawn button = Make($"button {role}", content);
            button.ActivatesOnPress = activatesOnPress;
            return button;
        }

        /// <inheritdoc/>
        public Drawn MakePopUpList(ElementRole role) => Make($"pop-up list {role}");

        /// <inheritdoc/>
        public Drawn MakeListRow(Drawn content) => Make("row", content);

        /// <inheritdoc/>
        public Drawn MakePopUp(Drawn button, Drawn list, PopUpAlignment alignment, Action closed) {
            Drawn popUp = Make("pop-up", list);
            popUp.Alignment = alignment;
            popUp.Closed = closed;
            return popUp;
        }

        /// <inheritdoc/>
        public Drawn MakeTextBox(ElementRole role) => Make($"text box {role}");

        /// <inheritdoc/>
        public Drawn MakeStrip(ITabStrip strip, Drawn leading, Drawn trailing) => Make("strip", leading, trailing);

        /// <inheritdoc/>
        public Drawn MakeStripEntry(Drawn content, Action choose) {
            Drawn entry = Make("strip entry", content);
            entry.Click = choose;
            return entry;
        }

        /// <inheritdoc/>
        public void SetTitle(Drawn window, string title) => window.Value = title;

        /// <inheritdoc/>
        public void SetChildren(Drawn container, ContainerDirection direction,
            IReadOnlyList<(Drawn Drawn, bool Fills)> children) {
            container.Children = [.. children.Select(static child => child.Drawn)];
            container.FillingChildren =
                [.. children.Where(static child => child.Fills).Select(static child => child.Drawn)];
        }

        /// <inheritdoc/>
        public void SetRows(Drawn list, IReadOnlyList<Drawn> rows) => list.Children = rows;

        /// <inheritdoc/>
        public void SetEntries(Drawn strip, IReadOnlyList<Drawn> entries) => strip.EntriesPutIn.Add(entries);

        /// <inheritdoc/>
        public void SetSelected(Drawn entry, bool selected) => entry.IsSelected = selected;

        /// <inheritdoc/>
        public void SetText(Drawn drawn, string text) => drawn.Value = text;

        /// <inheritdoc/>
        public void SetCharacter(Drawn drawn, string character) => drawn.Value = character;

        /// <inheritdoc/>
        public void SetPicture(Drawn drawn, string name) => drawn.Value = name;

        /// <inheritdoc/>
        public void SetBoxText(Drawn drawn, string text) => drawn.Value = text;

        /// <inheritdoc/>
        public void SetPlaceholder(Drawn drawn, string placeholder) => drawn.Placeholder = placeholder;

        /// <inheritdoc/>
        public void SetAccessibleName(Drawn drawn, string name) => drawn.AccessibleName = name;

        /// <inheritdoc/>
        public void SetOpen(Drawn popUp, bool open) => popUp.IsOpen = open;

        /// <inheritdoc/>
        public void SetShown(Drawn drawn, ElementRole role, bool shown) => drawn.IsShown = shown;

        /// <inheritdoc/>
        public void SetEnabled(Drawn drawn, bool enabled) => drawn.IsEnabled = enabled;

        /// <inheritdoc/>
        public void OnClick(Drawn button, Action click) => button.Click = click;

        /// <inheritdoc/>
        public void OnContextRequest(Drawn button, Action request) => button.ContextRequest = request;

        /// <inheritdoc/>
        public void OnEdit(Drawn box, Action<string> edit) => box.Edit = edit;

        /// <inheritdoc/>
        public void RunOnUIThread(Drawn drawn, Action action) => action();

        /// <inheritdoc/>
        public void Focus(Drawn drawn) => Focused.Add(drawn);

        /// <summary>
        /// A new drawn object of <paramref name="kind"/> with <paramref name="children"/>, recorded in
        /// <see cref="Made"/>.
        /// </summary>
        private Drawn Make(string kind, params Drawn[] children) {
            Drawn drawn = new(kind) { Children = children };
            Made.Add(drawn);
            return drawn;
        }
    }
}