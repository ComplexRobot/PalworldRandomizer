using System.Windows;
using System.Windows.Controls;
using System.Windows.Shell;

namespace PalworldRandomizer.Windows;

/// <summary>
/// A drawn text box: a text box with a placeholder over it while its text is empty. It takes input in the title area.
/// </summary>
internal sealed class PlaceholderBox : Grid {
    /// <summary>
    /// The resource of the color of the placeholder.
    /// </summary>
    private const string PlaceholderForegroundKey = "TextFillColorSecondaryBrush";

    /// <summary>
    /// The space at the left of the placeholder, where the text box starts its text.
    /// </summary>
    private static readonly Thickness PlaceholderMargin = new(11, 0, 0, 0);

    /// <summary>
    /// The text box that takes the user's text.
    /// </summary>
    private readonly TextBox input = new();

    /// <summary>
    /// The placeholder over the text box, which lets the pointer through to it.
    /// </summary>
    private readonly TextBlock placeholder = new() {
        IsHitTestVisible = false,
        VerticalAlignment = VerticalAlignment.Center,
        Margin = PlaceholderMargin,
    };

    /// <summary>
    /// An empty text box with an empty placeholder.
    /// </summary>
    public PlaceholderBox() {
        placeholder.SetResourceReference(TextBlock.ForegroundProperty, PlaceholderForegroundKey);
        Children.Add(input);
        Children.Add(placeholder);
        WindowChrome.SetIsHitTestVisibleInChrome(this, true);
    }

    /// <summary>
    /// Puts <paramref name="text"/> into the text box when it differs from the text there, and shows the placeholder
    /// only while <paramref name="text"/> is empty.
    /// </summary>
    public void ShowText(string text) {
        if (input.Text != text) {
            input.Text = text;
        }

        placeholder.Visibility = text.Length == 0 ? Visibility.Visible : Visibility.Collapsed;
    }

    /// <summary>
    /// Sets the text of the placeholder to <paramref name="text"/>.
    /// </summary>
    public void ShowPlaceholder(string text) => placeholder.Text = text;

    /// <summary>
    /// Runs <paramref name="edit"/> with the new text each time the text in the text box changes.
    /// </summary>
    public void OnEdit(Action<string> edit) => input.TextChanged += (_, _) => edit(input.Text);
}