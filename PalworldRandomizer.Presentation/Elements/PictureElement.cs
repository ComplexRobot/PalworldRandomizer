namespace PalworldRandomizer.Presentation.Elements;

/// <summary>
/// An element that shows a picture that each UI ships.
/// </summary>
public sealed class PictureElement : Element {
    /// <summary>
    /// The name of the picture: the path of its file below the folder of the pictures in each UI, with / between
    /// folders, such as <c>icon.ico</c> or <c>Flags/de.png</c>.
    /// </summary>
    public string Name { get; set => Set(ref field, value); } = "";
}