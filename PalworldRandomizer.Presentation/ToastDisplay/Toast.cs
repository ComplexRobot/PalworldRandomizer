namespace PalworldRandomizer.Presentation.ToastDisplay;

/// <summary>
/// One toast on screen. An important one stays until the user closes it.
/// </summary>
public sealed class Toast(string title, string text, bool important) {
    /// <summary>
    /// The title of the toast.
    /// </summary>
    public string Title { get; } = title;

    /// <summary>
    /// The text below the title.
    /// </summary>
    public string Text { get; } = text;

    /// <summary>
    /// Whether the toast stays until the user closes it.
    /// </summary>
    public bool Important { get; } = important;
}