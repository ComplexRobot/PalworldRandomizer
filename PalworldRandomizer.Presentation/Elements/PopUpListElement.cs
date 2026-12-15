namespace PalworldRandomizer.Presentation.Elements;

/// <summary>
/// A list that a UI opens under the button that holds it as its <see cref="ButtonElement.PopUp"/>, lined up with the
/// edge of the button that <see cref="Alignment"/> names. The list is open while <see cref="Element.IsShown"/> is true,
/// and it starts closed. A UI calls <see cref="Pick"/> when the user picks an item, and sets
/// <see cref="Element.IsShown"/> to false when it closes the list for another reason, such as a click outside it.
/// </summary>
public sealed class PopUpListElement : Element {
    /// <summary>
    /// Runs with the index of the item picked.
    /// </summary>
    private readonly Action<int> pick;

    /// <summary>
    /// A closed list that runs <paramref name="pick"/> with the index of each item picked.
    /// </summary>
    public PopUpListElement(Action<int> pick) {
        this.pick = pick;
        IsShown = false;
    }

    /// <summary>
    /// What each item shows, in the order of the list. Setting it keeps a copy of the list given and raises
    /// <see cref="Element.Changed"/>.
    /// </summary>
    public IReadOnlyList<Element> Items { get; set => Set(ref field, [.. value]); } = [];

    /// <summary>
    /// The edge of the button that the list lines up with, the left edge unless set.
    /// </summary>
    public PopUpAlignment Alignment { get; init; }

    /// <summary>
    /// Closes the list and runs its action with <paramref name="index"/>, the index of the item picked in
    /// <see cref="Items"/>.
    /// </summary>
    public void Pick(int index) {
        IsShown = false;
        pick(index);
    }
}