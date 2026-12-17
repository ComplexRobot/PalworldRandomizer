using Avalonia.Controls;
using Avalonia.Controls.Primitives;
using Avalonia.Headless.NUnit;
using Avalonia.Interactivity;
using Avalonia.Media;
using Avalonia.Threading;
using Avalonia.VisualTree;
using NUnit.Framework;
using PalworldRandomizer.Avalonia;
using PalworldRandomizer.Presentation.Elements;

namespace ShellTests;

/// <summary>
/// Headless tests of elements drawn on their own with Avalonia controls through <see cref="FrameworkDrawing"/> and
/// presentation's <see cref="TreeRenderer{TDrawn}"/>, in a test window of the real app.
/// </summary>
public sealed class FrameworkDrawingTests {
    /// <summary>
    /// The width of the test window.
    /// </summary>
    private const double _windowWidth = 400;

    /// <summary>
    /// The height of the test window.
    /// </summary>
    private const double _windowHeight = 200;

    /// <summary>
    /// A drawn text shows the element's text, follows a change of it and takes no space while the element is not
    /// shown.
    /// </summary>
    [AvaloniaTest]
    public void ADrawnTextFollowsItsElement() {
        TextElement element = new() { Text = "First" };
        Control drawn = Show(element);
        TextBlock text = drawn.GetVisualDescendants().OfType<TextBlock>().Single();
        element.Text = "Second";
        element.IsShown = false;
        Assert.That(text.Text, Is.EqualTo("Second"));
        Assert.That(drawn.IsVisible, Is.False);
    }

    /// <summary>
    /// A child that stays in a container keeps the control it was drawn as, and a child that left is taken out.
    /// </summary>
    [AvaloniaTest]
    public void AContainerKeepsTheControlOfAChildThatStays() {
        SymbolElement stays = new() { Character = "\uF109" };
        ContainerElement container = new() {
            Direction = ContainerDirection.Horizontal,
            Children = [new PictureElement { Name = "icon.ico" }, stays],
        };
        Control drawn = Show(container);
        TextBlock symbol = drawn.GetVisualDescendants().OfType<TextBlock>().Single();
        container.Children = [stays, new TextElement()];
        Grid grid = drawn.GetVisualDescendants().OfType<Grid>().First();
        Assert.That(grid.Children[0], Is.SameAs(symbol));
        Assert.That(grid.Children, Has.Count.EqualTo(2));
        Assert.That(drawn.GetVisualDescendants().OfType<Image>(), Is.Empty);
    }

    /// <summary>
    /// A symbol is drawn in the Fluent symbol font of the resources, and a picture from the resources.
    /// </summary>
    [AvaloniaTest]
    public void SymbolsAndPicturesComeFromTheResources() {
        Control drawn = Show(new ContainerElement {
            Children = [
                new SymbolElement { Character = "\uF109" },
                new PictureElement { Role = ElementRole.AppIcon, Name = "icon.ico" },
            ],
        });
        TextBlock symbol = drawn.GetVisualDescendants().OfType<TextBlock>().Single();
        Assert.That(new Typeface(symbol.FontFamily).GlyphTypeface.FamilyName, Is.EqualTo("FluentSystemIcons-Regular"));
        Assert.That(drawn.GetVisualDescendants().OfType<Image>().Single().Source, Is.Not.Null);
    }

    /// <summary>
    /// Drawing a kind of element that presentation's renderer does not draw is an error.
    /// </summary>
    [AvaloniaTest]
    public void AKindWithoutADrawingIsAnError() =>
        Assert.Throws<ArgumentOutOfRangeException>(static () => Draw(new UnknownElement()));

    /// <summary>
    /// A click on a drawn button activates its element.
    /// </summary>
    [AvaloniaTest]
    public void AClickActivatesTheButton() {
        int activations = 0;
        var drawn = (Button)Draw(new ButtonElement(() => activations++) { Content = new TextElement() });
        drawn.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
        Assert.That(activations, Is.EqualTo(1));
    }

    /// <summary>
    /// A drawn button is clicked on the press when its element activates on press, and on the release otherwise.
    /// </summary>
    [AvaloniaTest]
    public void AButtonIsClickedOnThePressOnlyWhenItActivatesOnPress() {
        var onPress = (Button)Draw(new ButtonElement(static () => { }) {
            Content = new TextElement(),
            ActivatesOnPress = true,
        });
        var onRelease = (Button)Draw(new ButtonElement(static () => { }) { Content = new TextElement() });
        Assert.That((onPress.ClickMode, onRelease.ClickMode), Is.EqualTo((ClickMode.Press, ClickMode.Release)));
    }

    /// <summary>
    /// A drawn text box shows the element's text and placeholder, and hands an edit to the element.
    /// </summary>
    [AvaloniaTest]
    public void ATextBoxShowsAndHandsOnItsText() {
        List<string> edits = [];
        TextBoxElement element = new(edits.Add) { Text = "first", Placeholder = "hint" };
        var drawn = (TextBox)Draw(element);
        Assert.That((drawn.Text, drawn.PlaceholderText), Is.EqualTo(("first", "hint")));
        drawn.Text = "second";
        Dispatcher.UIThread.RunJobs();
        Assert.That((element.Text, edits[^1]), Is.EqualTo(("second", "second")));
    }

    /// <summary>
    /// The pop-up of a button is open while its list is shown, a click on a row picks that row's item and closes
    /// it, and the list stops being shown when the pop-up closes on its own.
    /// </summary>
    [AvaloniaTest]
    public void AButtonOpensItsListWhileTheListIsShown() {
        List<int> picks = [];
        PopUpListElement list = new(picks.Add) { Items = [new TextElement(), new TextElement()] };
        Control drawn = Show(new ButtonElement(static () => { }) { Content = new TextElement(), PopUp = list });
        Popup popUp = drawn.GetVisualDescendants().OfType<Popup>().Single();
        list.IsShown = true;
        Assert.That(popUp.IsOpen, Is.True);
        ((StackPanel)((FlyoutPresenter)popUp.Child!).Content!).Children[1]
            .RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
        Assert.That((picks.Single(), popUp.IsOpen), Is.EqualTo((1, false)));
        list.IsShown = true;
        popUp.IsOpen = false;
        Assert.That(list.IsShown, Is.False);
    }

    /// <summary>
    /// The pop-up of a list opens under the left edge of its button by default and under the right edge when the
    /// list lines up with the right edge.
    /// </summary>
    [AvaloniaTest]
    public void APopUpLinesUpWithTheEdgeThatItsListNames() {
        Assert.That(PlacementOf(new(static _ => { })), Is.EqualTo(PlacementMode.BottomEdgeAlignedLeft));
        Assert.That(PlacementOf(new(static _ => { }) { Alignment = PopUpAlignment.Right }),
            Is.EqualTo(PlacementMode.BottomEdgeAlignedRight));
    }

    /// <summary>
    /// On desktop the window's tree is drawn as a window that holds the drawn content and follows the title.
    /// </summary>
    [AvaloniaTest]
    public void ADesktopWindowHoldsTheContentAndFollowsTheTitle() {
        WindowElement element = new() { Title = "First", Content = new TextElement() };
        FrameworkDrawing desktop = new(static content => new Window { Content = content });
        var drawn = (Window)new TreeRenderer<Control>(desktop).Draw(element);
        element.Title = "Second";
        Assert.That((drawn.Title, drawn.Content is Border), Is.EqualTo(("Second", true)));
    }

    /// <summary>
    /// In the browser the window's tree is drawn as its drawn content alone, and a new title changes nothing.
    /// </summary>
    [AvaloniaTest]
    public void TheBrowserShowsTheContentAsTheWindow() {
        WindowElement element = new() { Title = "First", Content = new TextElement { Text = "Content" } };
        Control drawn = Draw(element);
        element.Title = "Second";
        Assert.That(((TextBlock)((Border)drawn).Child!).Text, Is.EqualTo("Content"));
    }

    /// <summary>
    /// Draws <paramref name="element"/> with Avalonia controls, with the window's content as the window, as the
    /// browser does.
    /// </summary>
    private static Control Draw(Element element) =>
        new TreeRenderer<Control>(new FrameworkDrawing(static content => content)).Draw(element);

    /// <summary>
    /// Draws <paramref name="element"/> and shows it in a new test window.
    /// </summary>
    /// <param name="element">The element to draw.</param>
    /// <returns>The drawn control, once the window has settled.</returns>
    private static Control Show(Element element) {
        Control drawn = Draw(element);
        TestInput.Settle(TestWindows.Show(drawn, _windowWidth, _windowHeight));
        return drawn;
    }

    /// <summary>
    /// The placement of the pop-up drawn for a button with <paramref name="list"/>.
    /// </summary>
    private static PlacementMode PlacementOf(PopUpListElement list) =>
        Show(new ButtonElement(static () => { }) { Content = new TextElement(), PopUp = list })
            .GetVisualDescendants().OfType<Popup>().Single().Placement;

    /// <summary>
    /// A kind of element that presentation's renderer does not draw.
    /// </summary>
    private sealed class UnknownElement : Element { }
}