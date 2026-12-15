using Avalonia.Controls;
using Avalonia.Headless.NUnit;
using Avalonia.Interactivity;
using Avalonia.Threading;
using NUnit.Framework;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Views;

namespace ShellTests;

/// <summary>
/// Headless tests of the elements that take input, drawn through <see cref="InputRenderers"/> without the views.
/// </summary>
public sealed class InputRenderersTests {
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
    /// Draws <paramref name="element"/> with the drawing function that <see cref="InputRenderers.Register"/> puts into
    /// a table for its type, and each child as an empty text block.
    /// </summary>
    private static Control Draw(Element element) {
        Dictionary<Type, Func<Element, Func<Element, Control>, Control>> table = [];
        InputRenderers.Register(table);
        return table[element.GetType()](element, static _ => new TextBlock());
    }
}