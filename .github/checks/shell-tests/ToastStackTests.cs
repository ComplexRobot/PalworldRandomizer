using Avalonia;
using Avalonia.Controls;
using Avalonia.Headless.NUnit;
using Avalonia.VisualTree;
using NUnit.Framework;
using PalworldRandomizer.Avalonia;
using PalworldRandomizer.Presentation.ToastDisplay;
using PalworldRandomizer.Presentation.ViewModels;

namespace ShellTests;

/// <summary>
/// Tests of the drawn toast stack in the drawn window's tree, in the real app started with no application lifetime.
/// </summary>
public sealed class ToastStackTests {
    /// <summary>
    /// The width of the test window.
    /// </summary>
    private const double _windowWidth = 800;

    /// <summary>
    /// The height of the test window.
    /// </summary>
    private const double _windowHeight = 450;

    /// <summary>
    /// The text of a toast's close button.
    /// </summary>
    private const string _closeText = "×";

    /// <summary>
    /// The app runs with no lifetime, and a toast of the list that the tree lays over the page is drawn in the toast
    /// stack.
    /// </summary>
    [AvaloniaTest]
    public void ToastLandsInTheToastStack() {
        Assert.That(Application.Current, Is.TypeOf<App>());
        Assert.That(Application.Current!.ApplicationLifetime, Is.Null);
        ShownWindow shown = Show();
        shown.Toasts.Show(new("Title", "Text", true));
        Assert.That(DrawnTexts(shown), Is.EqualTo((string[])["Title", "Text", _closeText]));
    }

    /// <summary>
    /// A click on a toast's X closes that toast in the list, and the toast stack stops drawing it.
    /// </summary>
    [AvaloniaTest]
    public void TheXClosesItsToast() {
        ShownWindow shown = Show();
        Toast second = new("Second", "Text", true);
        shown.Toasts.Show(new("First", "Text", true));
        shown.Toasts.Show(second);
        shown.Settle();
        Control firstCard = shown.Drawn<Control>(shown.ToastStack.Children[0]);
        shown.Click(firstCard.GetVisualDescendants().OfType<Button>().Single());
        Assert.That(shown.Toasts.Toasts, Is.EqualTo((Toast[])[second]));
        Assert.That(DrawnTexts(shown), Is.EqualTo((string[])["Second", "Text", _closeText]));
    }

    /// <summary>
    /// Shows the drawn tree of a new English shell in a test window.
    /// </summary>
    private static ShownWindow Show() => ShownWindow.Alone(
        TestShell.Create(ShellTestData.English(), ShellTestData.Version, BuildKind.Desktop), _windowWidth,
        _windowHeight);

    /// <summary>
    /// The texts drawn in the toast stack of <paramref name="shown"/> once the window has settled, from the top.
    /// </summary>
    private static List<string?> DrawnTexts(ShownWindow shown) {
        shown.Settle();
        return [.. shown.Drawn<Control>(shown.ToastStack).GetVisualDescendants().OfType<TextBlock>()
            .Where(text => text.IsEffectivelyVisible)
            .Select(text => text.Text)];
    }
}