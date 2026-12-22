namespace PalworldRandomizer.Presentation.Elements;

/// <summary>
/// The window, the root of the tree.
/// </summary>
public sealed class WindowElement : Element {
    /// <summary>
    /// The title of the window, which the system shows outside its content.
    /// </summary>
    public string Title { get; set => Set(ref field, value); } = "";

    /// <summary>
    /// What the window shows.
    /// </summary>
    public required Element Content { get; init; }
}