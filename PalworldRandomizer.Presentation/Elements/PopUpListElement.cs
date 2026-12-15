namespace PalworldRandomizer.Presentation.Elements;

/// <summary>
/// A list that a UI opens under the button that holds it as its <see cref="ButtonElement.PopUp"/>, lined up with the
/// edge of the button that <see cref="Alignment"/> names. The list is open while <see cref="Element.IsShown"/> is true,
/// and it starts closed. <see cref="Open"/> opens it with the keyboard focus on its first row, and the focus moves from
/// row to row, round from the last row to the first and back. <see cref="Close"/> and <see cref="Pick"/> close it and
/// give the focus back to its button. A UI calls <see cref="Pick"/> when the user picks an item, and sets
/// <see cref="Element.IsShown"/> to false when it closes the list for another reason, such as a click outside it.
/// </summary>
public sealed class PopUpListElement : Element {
    /// <summary>
    /// The index of the row that has the focus when the list opens.
    /// </summary>
    private const int FirstRow = 0;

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
    /// Raised when the keyboard focus moves to the row of <see cref="FocusedRow"/>.
    /// </summary>
    public event EventHandler? RowFocused;

    /// <summary>
    /// Raised when the list closes by <see cref="Close"/> or <see cref="Pick"/>, and the keyboard focus goes back to
    /// the button that holds the list.
    /// </summary>
    public event EventHandler? FocusReturned;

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
    /// The index in <see cref="Items"/> of the row that the keyboard focus last moved to.
    /// </summary>
    public int FocusedRow { get; private set; }

    /// <summary>
    /// Opens the list and moves the keyboard focus to its first row.
    /// </summary>
    public void Open() {
        IsShown = true;
        FocusRow(FirstRow);
    }

    /// <summary>
    /// Moves the keyboard focus to the next row, or from the last row to the first.
    /// </summary>
    public void FocusNextRow() => FocusRow((FocusedRow + 1) % Items.Count);

    /// <summary>
    /// Moves the keyboard focus to the row before, or from the first row to the last.
    /// </summary>
    public void FocusPreviousRow() => FocusRow((FocusedRow + Items.Count - 1) % Items.Count);

    /// <summary>
    /// Closes the list and gives the keyboard focus back to its button.
    /// </summary>
    public void Close() {
        IsShown = false;
        FocusReturned?.Invoke(this, EventArgs.Empty);
    }

    /// <summary>
    /// Closes the list as <see cref="Close"/> does and runs its action with <paramref name="index"/>, the index of the
    /// item picked in <see cref="Items"/>.
    /// </summary>
    public void Pick(int index) {
        Close();
        pick(index);
    }

    /// <summary>
    /// Moves the keyboard focus to the row at <paramref name="row"/>.
    /// </summary>
    private void FocusRow(int row) {
        FocusedRow = row;
        RowFocused?.Invoke(this, EventArgs.Empty);
    }
}