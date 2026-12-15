namespace PalworldRandomizer.Presentation.Elements;

/// <summary>
/// A box in which the user edits one line of text. A UI calls <see cref="Edit"/> with the text after each edit.
/// </summary>
/// <param name="edit">Runs with the text after each edit.</param>
public sealed class TextBoxElement(Action<string> edit) : Element {
    /// <summary>
    /// The text in the box.
    /// </summary>
    public string Text { get; set => Set(ref field, value); } = "";

    /// <summary>
    /// The text that the box shows while it is empty.
    /// </summary>
    public string Placeholder { get; set => Set(ref field, value); } = "";

    /// <summary>
    /// Takes <paramref name="text"/> as the text in the box and runs the box's action with it.
    /// </summary>
    public void Edit(string text) {
        Text = text;
        edit(text);
    }
}