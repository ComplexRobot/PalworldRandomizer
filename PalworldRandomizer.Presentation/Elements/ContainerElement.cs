namespace PalworldRandomizer.Presentation.Elements;

/// <summary>
/// An element that puts its children in its <see cref="Direction"/>.
/// </summary>
public sealed class ContainerElement : Element {
    /// <summary>
    /// The way in which the container puts its children.
    /// </summary>
    public ContainerDirection Direction { get; init; }

    /// <summary>
    /// Whether the container scrolls its children when they do not fit.
    /// </summary>
    public bool Scrolls { get; init; }

    /// <summary>
    /// The children in their order. Setting it keeps a copy of the list given and raises <see cref="Element.Changed"/>.
    /// </summary>
    public IReadOnlyList<Element> Children { get; set => Set(ref field, [.. value]); } = [];
}