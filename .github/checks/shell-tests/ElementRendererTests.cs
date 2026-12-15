using Avalonia.Controls;
using Avalonia.Headless.NUnit;
using Avalonia.Media;
using Avalonia.VisualTree;
using NUnit.Framework;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Views;

namespace ShellTests;

/// <summary>
/// Headless tests of the elements that the <see cref="ElementRenderer"/> draws on their own, in a test window of the
/// real app.
/// </summary>
public sealed class ElementRendererTests {
    /// <summary>
    /// The width of the test window.
    /// </summary>
    private const double WindowWidth = 400;

    /// <summary>
    /// The height of the test window.
    /// </summary>
    private const double WindowHeight = 200;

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
    /// Drawing a kind of element that has no drawing function is an error.
    /// </summary>
    [AvaloniaTest]
    public void AKindWithoutADrawingIsAnError() =>
        Assert.Throws<KeyNotFoundException>(static () => new ElementRenderer().Render(new UnknownElement()));

    /// <summary>
    /// Draws <paramref name="element"/> with a new renderer and shows it in a new test window.
    /// </summary>
    /// <param name="element">The element to draw.</param>
    /// <returns>The drawn control, once the window has settled.</returns>
    private static Control Show(Element element) {
        Control drawn = new ElementRenderer().Render(element);
        TestInput.Settle(TestWindows.Show(drawn, WindowWidth, WindowHeight));
        return drawn;
    }

    /// <summary>
    /// A kind of element that no drawing function draws.
    /// </summary>
    private sealed class UnknownElement : Element { }
}