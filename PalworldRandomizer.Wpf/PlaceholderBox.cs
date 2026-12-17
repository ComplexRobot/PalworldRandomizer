using System.Windows;
using System.Windows.Controls;
using System.Windows.Shell;

namespace PalworldRandomizer.Wpf;

/// <summary>
/// A drawn text box: a text box with a placeholder over it while its text is empty. It takes input in the title area.
/// </summary>
internal sealed class PlaceholderBox : Grid {
    /// <summary>
    /// The resource of the color of the placeholder.
    /// </summary>
    private const string _placeholderForegroundKey = "TextFillColorSecondaryBrush";

    /// <summary>
    /// The space at the left of the placeholder, where the text box starts its text.
    /// </summary>
    private static readonly Thickness _placeholderMargin = new(11, 0, 0, 0);

    /// <summary>
    /// The text box that takes the user's text.
    /// </summary>
    private readonly TextBox _input = new();

    /// <summary>
    /// The placeholder over the text box, which lets the pointer through to it.
    /// </summary>
    private readonly TextBlock _placeholder = new() {
        IsHitTestVisible = false,
        VerticalAlignment = VerticalAlignment.Center,
        Margin = _placeholderMargin,
    };

    /// <summary>
    /// An empty text box with an empty placeholder.
    /// </summary>
    public PlaceholderBox() {
        _placeholder.SetResourceReference(TextBlock.ForegroundProperty, _placeholderForegroundKey);
        Children.Add(_input);
        Children.Add(_placeholder);
        WindowChrome.SetIsHitTestVisibleInChrome(this, true);
    }

    /// <summary>
    /// Puts <paramref name="text"/> into the text box when it differs from the text there, and shows the placeholder
    /// only while <paramref name="text"/> is empty.
    /// </summary>
    public void ShowText(string text) {
        if (_input.Text != text) {
            _input.Text = text;
        }

        _placeholder.Visibility = text.Length == 0 ? Visibility.Visible : Visibility.Collapsed;
    }

    /// <summary>
    /// Sets the text of the placeholder to <paramref name="text"/>.
    /// </summary>
    public void ShowPlaceholder(string text) => _placeholder.Text = text;

    /// <summary>
    /// Runs <paramref name="edit"/> with the new text each time the text in the text box changes.
    /// </summary>
    public void OnEdit(Action<string> edit) => _input.TextChanged += (_, _) => edit(_input.Text);
}