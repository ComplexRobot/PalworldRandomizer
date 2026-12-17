namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Raises one event with and without <c>this.</c>.
/// </summary>
public sealed class QualifiedEvent {
    /// <summary>
    /// Raised by both methods.
    /// </summary>
    public event EventHandler? Raised;

    /// <summary>
    /// Raises the event through <c>this.</c>.
    /// </summary>
    public void Qualified() => this.Raised?.Invoke(this, EventArgs.Empty);

    /// <summary>
    /// Raises the event without <c>this.</c>.
    /// </summary>
    public void Unqualified() => Raised?.Invoke(this, EventArgs.Empty);
}