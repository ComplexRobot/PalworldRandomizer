namespace PalworldRandomizer.Presentation.Elements;

/// <summary>
/// What a UI drew for each child of a container. A child keeps what was drawn for it while it stays among the
/// children, and only a child that is new among them is drawn.
/// </summary>
/// <typeparam name="TDrawn">What a UI draws for a child.</typeparam>
/// <param name="draw">Draws a child.</param>
public sealed class DrawnChildren<TDrawn>(Func<Element, TDrawn> draw) where TDrawn : class {
    /// <summary>
    /// What was drawn for each child that the last call of <see cref="Of"/> was given.
    /// </summary>
    private Dictionary<Element, TDrawn> _drawn = [];

    /// <summary>
    /// What is drawn for each of <paramref name="children"/>, in their order: for a child that the last call was given,
    /// what was drawn for it then, and for any other child a new drawing. Forgets what was drawn for the children that
    /// are no longer among them.
    /// </summary>
    public IReadOnlyList<TDrawn> Of(IReadOnlyList<Element> children) {
        Dictionary<Element, TDrawn> earlier = _drawn;
        _drawn = children.ToDictionary(static child => child, child => earlier.GetValueOrDefault(child) ?? draw(child));
        return [.. children.Select(child => _drawn[child])];
    }
}