namespace PalworldRandomizer.Presentation.Elements;

/// <summary>
/// One element of the tree that describes the window. A UI draws an element by its kind and its
/// <see cref="Role"/>, and leaves it out while it is not shown.
/// </summary>
public abstract class Element {
    /// <summary>
    /// Raised on the thread that made the change when a value or the children of this element change. A change inside
    /// a child raises the child's event, not this one.
    /// </summary>
    public event EventHandler? Changed;

    /// <summary>
    /// The look of the element. The colors, fonts and sizes behind each role live in each UI.
    /// </summary>
    public ElementRole Role { get; init; }

    /// <summary>
    /// Whether the element takes the space that its container leaves free along the container's direction.
    /// </summary>
    public bool Fills { get; init; }

    /// <summary>
    /// Whether the element is shown. An element that is not shown takes no space.
    /// </summary>
    public bool IsShown { get; set => Set(ref field, value); } = true;

    /// <summary>
    /// Whether the element takes input.
    /// </summary>
    public bool IsEnabled { get; set => Set(ref field, value); } = true;

    /// <summary>
    /// The name by which assistive technology calls the element, or null when the texts in it name it.
    /// </summary>
    public string? AccessibleName { get; set => Set(ref field, value); }

    /// <summary>
    /// Puts <paramref name="value"/> into <paramref name="backing"/> and raises <see cref="Changed"/> when it differs
    /// from the value there.
    /// </summary>
    protected void Set<T>(ref T backing, T value) {
        if (EqualityComparer<T>.Default.Equals(backing, value)) {
            return;
        }

        backing = value;
        Changed?.Invoke(this, EventArgs.Empty);
    }
}