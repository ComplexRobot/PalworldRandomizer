namespace PalworldRandomizer.Presentation.Elements;

/// <summary>
/// A button that shows its <see cref="Content"/>. A UI calls <see cref="Activate"/> when the user clicks it and
/// <see cref="RequestContext"/> when the user asks for its context, such as by a right-click.
/// </summary>
/// <param name="activate">Runs when the button is activated.</param>
/// <param name="requestContext">Runs when the button's context is asked for, or null when the button has none.</param>
public sealed class ButtonElement(Action activate, Action? requestContext = null) : Element {
    /// <summary>
    /// What the button shows.
    /// </summary>
    public required Element Content { get; init; }

    /// <summary>
    /// The list that a UI opens under the button while the list is shown, or null when the button has none.
    /// </summary>
    public PopUpListElement? PopUp { get; init; }

    /// <summary>
    /// Whether a UI activates the button when the pointer presses it, instead of when the pointer releases it.
    /// </summary>
    public bool ActivatesOnPress { get; init; }

    /// <summary>
    /// Runs the button's action.
    /// </summary>
    public void Activate() => activate();

    /// <summary>
    /// Runs the action of the button's context, and does nothing when the button has none.
    /// </summary>
    public void RequestContext() => requestContext?.Invoke();
}