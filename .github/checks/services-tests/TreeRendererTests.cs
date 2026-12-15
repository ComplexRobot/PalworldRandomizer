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
/// Tests of the drawing of the window's tree with a fake framework that records what it is asked to make and set.
/// </summary>
public sealed class TreeRendererTests {
    /// <summary>
    /// The version that the shell of the strip test shows.
    /// </summary>
    private const string Version = "1.2.3-test";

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
        SetupSettings settings = new();
        LocalizedTexts texts = new(new Texts(settings, LocaleFiles.Read()));
        ShellViewModel shell = new(texts, new LanguageSelectorViewModel(settings, new LanguageList()),
            TimeProvider.System, Version, BuildKind.Desktop);
        StripElement strip = new HeaderTree(shell, texts, new SymbolCharacters()).Strip;
        Drawn drawn = new TreeRenderer<Drawn>(new FakeDrawing()).Draw(strip);
        Assert.That(drawn.Kind, Is.EqualTo("strip"));
        Assert.That(drawn.Children.Select(static child => child.Kind),
            Is.EqualTo((List<string>)["picture AppIcon", "container Toolbar"]));
    }

    /// <summary>
    /// Trial: one edit of the New Tab search after ten switches away and back draws as many page buttons as before.
    /// </summary>
    [Test]
    public void TrialSearchWorkStaysFlatOverTabSwitches() {
        (ShellViewModel shell, _, FakeDrawing drawing) = DrawnApp();
        ITabViewModel first = shell.SelectedTab;
        var page = (INewTabPageViewModel)first.Page;
        page.SearchText = "s";
        int before = LargeButtonsMade(drawing, () => page.SearchText = "");

        for (int round = 0; round < 10; round++) {
            shell.OpenSettingsCommand.Execute(null);
            shell.SelectedTab = first;
        }

        page.SearchText = "s";
        int after = LargeButtonsMade(drawing, () => page.SearchText = "");
        TestContext.Out.WriteLine($"TRIAL large buttons per edit: before={before} after={after}");
        Assert.That(after, Is.EqualTo(before));
    }

    /// <summary>
    /// Trial: a second toast keeps the drawn object of the first toast.
    /// </summary>
    [Test]
    public void TrialASecondToastKeepsTheFirstDrawn() {
        (_, ToastList toasts, FakeDrawing drawing) = DrawnApp();
        toasts.Show(new("A", "first", true));
        toasts.Show(new("B", "second", true));
        int made = drawing.Made.Count(static drawn => drawn.Kind == "container Toast");
        TestContext.Out.WriteLine($"TRIAL toast containers made for two toasts: {made}");
        Assert.That(made, Is.EqualTo(2));
    }

    /// <summary>
    /// Trial: after a close and an undo, the tab's earlier strip content no longer follows the tab.
    /// </summary>
    [Test]
    public void TrialUndoneTabDropsItsEarlierStripContent() {
        SetupSettings settings = new();
        LocalizedTexts texts = new(new Texts(settings, LocaleFiles.Read()));
        ShellViewModel shell = new(texts, new LanguageSelectorViewModel(settings, new LanguageList()),
            TimeProvider.System, Version, BuildKind.Desktop);
        HeaderTree header = new(shell, texts, new SymbolCharacters());
        ITabViewModel tab = shell.SelectedTab;
        var earlier = (ContainerElement)header.Strip.ContentOf(header.Strip.Strip.Entries[0]);
        int changes = 0;
        earlier.Children[1].Changed += (_, _) => changes++;
        shell.CloseTabCommand.Execute(tab);
        shell.RestoreTabCommand.Execute(shell.Entries.OfType<IClosedTabViewModel>().Single());
        var page = (INewTabPageViewModel)tab.Page;
        page.ChoosePageCommand.Execute(page.MatchingPages[0]);
        TestContext.Out.WriteLine($"TRIAL earlier strip title changes after undo: {changes}");
        Assert.That(changes, Is.Zero);
    }

    /// <summary>
    /// A shell on the app's texts with its window drawn by a fake framework, and the toasts over its page.
    /// </summary>
    private static (ShellViewModel Shell, ToastList Toasts, FakeDrawing Drawing) DrawnApp() {
        SetupSettings settings = new();
        LocalizedTexts texts = new(new Texts(settings, LocaleFiles.Read()));
        ShellViewModel shell = new(texts, new LanguageSelectorViewModel(settings, new LanguageList()),
            TimeProvider.System, Version, BuildKind.Desktop);
        SymbolCharacters symbols = new();
        ToastList toasts = new(new Notifier());
        WindowTree tree = new(shell, toasts, texts, symbols, new TextElement(),
            new PageTree(texts, symbols).ElementOf);
        FakeDrawing drawing = new();
        _ = new TreeRenderer<Drawn>(drawing).Draw(tree.Window);
        return (shell, toasts, drawing);
    }

    /// <summary>
    /// How many large buttons <paramref name="drawing"/> makes while <paramref name="act"/> runs.
    /// </summary>
    private static int LargeButtonsMade(FakeDrawing drawing, Action act) {
        int before = drawing.Made.Count(static drawn => drawn.Kind == "button LargeButton");
        act();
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
        /// Whether it was made to be clicked on the press instead of on the release.
        /// </summary>
        public bool ActivatesOnPress { get; set; }

        /// <summary>
        /// The edge of its button that it was made to line up with.
        /// </summary>
        public PopUpAlignment Alignment { get; set; }

        /// <summary>
        /// What a click runs.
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
        public Drawn MakeStrip(StripElement strip, Func<Element, Drawn> draw) =>
            Make("strip", draw(strip.Leading), draw(strip.Trailing));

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
        public void RunOnUiThread(Drawn drawn, Action action) => action();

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