using System.Text.Json;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Input;

namespace PalworldRandomizer.Presentation.Wire;

/// <summary>
/// Writes the updates that presentation sends a renderer, which make, change, focus and discard the renderer's drawn
/// nodes and set the input policy that the renderer follows. Each method adds one operation, whose tag is the method's
/// name, to the update being written, and <see cref="Take"/> ends that update and starts the next. A node is named by a
/// whole number from 1 up, and an operation that makes a node gives it a higher number than every node made before it.
/// An operation may name a node that an earlier update made and no update discarded since, or that an earlier operation
/// of its own update made. A renderer applies the updates in the order of their sequence, each one whole, and rejects
/// an update that fails a check, repeats a sequence or skips one, before it changes anything. Hiding a node keeps it
/// for later, and discarding it releases it for good.
/// </summary>
public sealed class UpdateWriter {
    /// <summary>
    /// The writers of the operations of the update being written, in their order.
    /// </summary>
    private readonly List<Action<Utf8JsonWriter>> _operations = [];

    /// <summary>
    /// The sequence of the last update taken, 0 before the first.
    /// </summary>
    private int _sequence;

    /// <summary>
    /// Makes the window <paramref name="node"/>, which shows <paramref name="content"/>.
    /// </summary>
    public void MakeWindow(int node, int content) =>
        Add(nameof(MakeWindow), node, writer => writer.WriteNumber(WireField.Content, content));

    /// <summary>
    /// Makes the container <paramref name="node"/> in the look of <paramref name="role"/>, which puts its children in
    /// <paramref name="direction"/> and scrolls along it when <paramref name="scrolls"/> is true.
    /// </summary>
    public void MakeContainer(int node, ElementRole role, ContainerDirection direction, bool scrolls) =>
        Add(nameof(MakeContainer), node, writer => {
            writer.WriteString(WireField.Role, WireNames.Roles.Name(role));
            writer.WriteString(WireField.Direction, WireNames.Directions.Name(direction));
            writer.WriteBoolean(WireField.Scrolls, scrolls);
        });

    /// <summary>
    /// Makes the text <paramref name="node"/> in the look of <paramref name="role"/>.
    /// </summary>
    public void MakeText(int node, ElementRole role) => AddWithRole(nameof(MakeText), node, role);

    /// <summary>
    /// Makes the symbol <paramref name="node"/> in the look of <paramref name="role"/>.
    /// </summary>
    public void MakeSymbol(int node, ElementRole role) => AddWithRole(nameof(MakeSymbol), node, role);

    /// <summary>
    /// Makes the picture <paramref name="node"/> in the look of <paramref name="role"/>.
    /// </summary>
    public void MakePicture(int node, ElementRole role) => AddWithRole(nameof(MakePicture), node, role);

    /// <summary>
    /// Makes the button <paramref name="node"/> in the look of <paramref name="role"/>, which shows
    /// <paramref name="content"/> and is clicked when the pointer presses it if <paramref name="activatesOnPress"/> is
    /// true, and when the pointer releases it otherwise.
    /// </summary>
    public void MakeButton(int node, ElementRole role, int content, bool activatesOnPress) =>
        Add(nameof(MakeButton), node, writer => {
            writer.WriteString(WireField.Role, WireNames.Roles.Name(role));
            writer.WriteNumber(WireField.Content, content);
            writer.WriteBoolean(WireField.ActivatesOnPress, activatesOnPress);
        });

    /// <summary>
    /// Makes the box of a pop-up list <paramref name="node"/> in the look of <paramref name="role"/>.
    /// </summary>
    public void MakePopUpList(int node, ElementRole role) => AddWithRole(nameof(MakePopUpList), node, role);

    /// <summary>
    /// Makes the row of a pop-up list <paramref name="node"/>, which shows <paramref name="content"/>.
    /// </summary>
    public void MakeListRow(int node, int content) =>
        Add(nameof(MakeListRow), node, writer => writer.WriteNumber(WireField.Content, content));

    /// <summary>
    /// Makes the pop-up <paramref name="node"/>, which opens under the button <paramref name="button"/>, lined up with
    /// the edge that <paramref name="alignment"/> names, and holds the pop-up list <paramref name="list"/>.
    /// </summary>
    public void MakePopUp(int node, int button, int list, PopUpAlignment alignment) =>
        Add(nameof(MakePopUp), node, writer => {
            writer.WriteNumber(WireField.Button, button);
            writer.WriteNumber(WireField.List, list);
            writer.WriteString(WireField.Alignment, WireNames.Alignments.Name(alignment));
        });

    /// <summary>
    /// Makes the text box <paramref name="node"/> in the look of <paramref name="role"/>.
    /// </summary>
    public void MakeTextBox(int node, ElementRole role) => AddWithRole(nameof(MakeTextBox), node, role);

    /// <summary>
    /// Makes the tab strip <paramref name="node"/>, which shows <paramref name="leading"/> before its first tab and
    /// <paramref name="trailing"/> at the right end of its first row.
    /// </summary>
    public void MakeStrip(int node, int leading, int trailing) => Add(nameof(MakeStrip), node, writer => {
        writer.WriteNumber(WireField.Leading, leading);
        writer.WriteNumber(WireField.Trailing, trailing);
    });

    /// <summary>
    /// Makes the entry of a tab strip <paramref name="node"/>, which shows <paramref name="content"/>.
    /// </summary>
    public void MakeStripEntry(int node, int content) =>
        Add(nameof(MakeStripEntry), node, writer => writer.WriteNumber(WireField.Content, content));

    /// <summary>
    /// Sets the title of the window <paramref name="node"/> to <paramref name="title"/>.
    /// </summary>
    public void SetTitle(int node, string title) =>
        Add(nameof(SetTitle), node, writer => writer.WriteString(WireField.Title, title));

    /// <summary>
    /// Puts <paramref name="children"/> into the container <paramref name="node"/>, in their order and in place of its
    /// children before. A child that fills takes the free space of the container.
    /// </summary>
    public void SetChildren(int node, IReadOnlyList<(int Node, bool Fills)> children) =>
        Add(nameof(SetChildren), node, writer =>
            WriteList(writer, WireField.Children, children, static (item, child) => {
                item.WriteNumber(WireField.Node, child.Node);
                item.WriteBoolean(WireField.Fills, child.Fills);
            }));

    /// <summary>
    /// Puts the rows <paramref name="rows"/> into the pop-up list <paramref name="node"/>, in their order and in place
    /// of its rows before.
    /// </summary>
    public void SetRows(int node, IReadOnlyList<int> rows) =>
        Add(nameof(SetRows), node, writer => WriteNodes(writer, WireField.Rows, rows));

    /// <summary>
    /// Puts the entries <paramref name="entries"/> into the tab strip <paramref name="node"/>, in their order and in
    /// place of its entries before.
    /// </summary>
    public void SetEntries(int node, IReadOnlyList<int> entries) =>
        Add(nameof(SetEntries), node, writer => WriteNodes(writer, WireField.Entries, entries));

    /// <summary>
    /// Marks the entry of a tab strip <paramref name="node"/> as the entry of the selected tab when
    /// <paramref name="selected"/> is true, and unmarks it otherwise.
    /// </summary>
    public void SetSelected(int node, bool selected) =>
        Add(nameof(SetSelected), node, writer => writer.WriteBoolean(WireField.Selected, selected));

    /// <summary>
    /// Sets the text that the text <paramref name="node"/> shows to <paramref name="text"/>, which the renderer shows
    /// as text and never reads as markup or code.
    /// </summary>
    public void SetText(int node, string text) =>
        Add(nameof(SetText), node, writer => writer.WriteString(WireField.Text, text));

    /// <summary>
    /// Sets the character that the symbol <paramref name="node"/> shows to <paramref name="character"/>.
    /// </summary>
    public void SetCharacter(int node, string character) =>
        Add(nameof(SetCharacter), node, writer => writer.WriteString(WireField.Character, character));

    /// <summary>
    /// Sets the picture that the picture <paramref name="node"/> shows to the one that <paramref name="name"/> names,
    /// such as <c>Flags/DE.png</c>.
    /// </summary>
    public void SetPicture(int node, string name) =>
        Add(nameof(SetPicture), node, writer => writer.WriteString(WireField.Name, name));

    /// <summary>
    /// Sets the text in the text box <paramref name="node"/> to <paramref name="text"/>.
    /// </summary>
    public void SetBoxText(int node, string text) =>
        Add(nameof(SetBoxText), node, writer => writer.WriteString(WireField.Text, text));

    /// <summary>
    /// Sets the text that the text box <paramref name="node"/> shows while it is empty to
    /// <paramref name="placeholder"/>.
    /// </summary>
    public void SetPlaceholder(int node, string placeholder) =>
        Add(nameof(SetPlaceholder), node, writer => writer.WriteString(WireField.Placeholder, placeholder));

    /// <summary>
    /// Sets the name by which assistive technology calls <paramref name="node"/> to <paramref name="name"/>.
    /// </summary>
    public void SetAccessibleName(int node, string name) =>
        Add(nameof(SetAccessibleName), node, writer => writer.WriteString(WireField.Name, name));

    /// <summary>
    /// Opens the pop-up <paramref name="node"/> when <paramref name="open"/> is true and closes it otherwise.
    /// </summary>
    public void SetOpen(int node, bool open) =>
        Add(nameof(SetOpen), node, writer => writer.WriteBoolean(WireField.Open, open));

    /// <summary>
    /// Shows <paramref name="node"/> when <paramref name="shown"/> is true and hides it in the way of its role
    /// otherwise. A hidden node stays drawn, so that it can be shown again.
    /// </summary>
    public void SetShown(int node, bool shown) =>
        Add(nameof(SetShown), node, writer => writer.WriteBoolean(WireField.Shown, shown));

    /// <summary>
    /// Lets <paramref name="node"/> take input when <paramref name="enabled"/> is true and not otherwise.
    /// </summary>
    public void SetEnabled(int node, bool enabled) =>
        Add(nameof(SetEnabled), node, writer => writer.WriteBoolean(WireField.Enabled, enabled));

    /// <summary>
    /// Puts the entries of the tab strip <paramref name="node"/> at <paramref name="places"/>, and gives the strip the
    /// height <paramref name="height"/> and the node at the right end of its first row the left side
    /// <paramref name="trailingLeft"/>.
    /// </summary>
    public void SetPlaces(int node, IReadOnlyList<NodePlace> places, double height, double trailingLeft) =>
        Add(nameof(SetPlaces), node, writer => {
            WriteList(writer, WireField.Places, places, static (item, place) => {
                item.WriteNumber(WireField.Node, place.Node);
                item.WriteNumber(WireField.Left, place.Left);
                item.WriteNumber(WireField.Top, place.Top);
                item.WriteNumber(WireField.Width, place.Width);
                item.WriteNumber(WireField.Height, place.Height);
            });
            writer.WriteNumber(WireField.Height, height);
            writer.WriteNumber(WireField.TrailingLeft, trailingLeft);
        });

    /// <summary>
    /// Moves the keyboard focus to <paramref name="node"/>.
    /// </summary>
    public void Focus(int node) => Add(nameof(Focus), node, static _ => { });

    /// <summary>
    /// Captures the pointer, while its button is down, for the tab strip <paramref name="node"/>, which drags a tab.
    /// </summary>
    public void CapturePointer(int node) => Add(nameof(CapturePointer), node, static _ => { });

    /// <summary>
    /// Releases <paramref name="nodes"/> for good, with what the renderer holds for them. No later operation names
    /// them.
    /// </summary>
    public void Discard(IReadOnlyList<int> nodes) =>
        Add(nameof(Discard), writer => WriteNodes(writer, WireField.Nodes, nodes));

    /// <summary>
    /// Has the renderer follow <paramref name="policy"/> in place of the input policy before, from the next input on.
    /// </summary>
    public void SetInputPolicy(InputPolicy policy) => Add(nameof(SetInputPolicy), writer => {
        WriteList(writer, WireField.KeyPresses, policy.KeyPresses, static (item, keyPress) => {
            item.WriteString(WireField.Key, WireNames.Keys.Name(keyPress.Key));
            WriteModifiers(item, WireField.Modifiers, keyPress.Modifiers);
        });
        WriteNames(writer, WireField.PointerButtons, [.. policy.PointerButtons.Select(WireNames.PointerButtons.Name)]);
        WriteModifiers(writer, WireField.TextDroppingModifiers, policy.TextDroppingModifiers);
        WriteModifiers(writer, WireField.TextKeepingModifiers, policy.TextKeepingModifiers);
    });

    /// <summary>
    /// The text of the update with the operations added since the last call, whose sequence is one higher than that
    /// of the update before, and starts the next update.
    /// </summary>
    public string Take() {
        _sequence++;
        string update = MessageText.Write(WireTag.Update, writer => {
            writer.WriteNumber(WireField.Sequence, _sequence);
            writer.WriteStartArray(WireField.Operations);
            _operations.ForEach(operation => operation(writer));
            writer.WriteEndArray();
        });
        _operations.Clear();
        return update;
    }

    /// <summary>
    /// Writes the list <paramref name="name"/> of the numbers of <paramref name="nodes"/>.
    /// </summary>
    private static void WriteNodes(Utf8JsonWriter writer, string name, IReadOnlyList<int> nodes) {
        writer.WriteStartArray(name);
        nodes.ToList().ForEach(writer.WriteNumberValue);
        writer.WriteEndArray();
    }

    /// <summary>
    /// Writes the list <paramref name="name"/> of <paramref name="names"/>.
    /// </summary>
    private static void WriteNames(Utf8JsonWriter writer, string name, IReadOnlyList<string> names) {
        writer.WriteStartArray(name);
        names.ToList().ForEach(writer.WriteStringValue);
        writer.WriteEndArray();
    }

    /// <summary>
    /// Writes the list <paramref name="name"/> of the names of the modifier keys in <paramref name="modifiers"/>.
    /// </summary>
    private static void WriteModifiers(Utf8JsonWriter writer, string name, ShellKeyModifiers modifiers) =>
        WriteNames(writer, name, WireNames.Modifiers.Names(modifier => modifiers.HasFlag(modifier)));

    /// <summary>
    /// Writes the list <paramref name="name"/> of an object for each of <paramref name="items"/>, whose fields
    /// <paramref name="fields"/> writes.
    /// </summary>
    private static void WriteList<T>(Utf8JsonWriter writer, string name, IReadOnlyList<T> items,
        Action<Utf8JsonWriter, T> fields) {
        writer.WriteStartArray(name);
        items.ToList().ForEach(item => {
            writer.WriteStartObject();
            fields(writer, item);
            writer.WriteEndObject();
        });
        writer.WriteEndArray();
    }

    /// <summary>
    /// Adds the operation <paramref name="kind"/> on <paramref name="node"/> in the look of <paramref name="role"/>.
    /// </summary>
    private void AddWithRole(string kind, int node, ElementRole role) =>
        Add(kind, node, writer => writer.WriteString(WireField.Role, WireNames.Roles.Name(role)));

    /// <summary>
    /// Adds the operation <paramref name="kind"/> on <paramref name="node"/>, with the other fields that
    /// <paramref name="fields"/> writes.
    /// </summary>
    private void Add(string kind, int node, Action<Utf8JsonWriter> fields) => Add(kind, writer => {
        writer.WriteNumber(WireField.Node, node);
        fields(writer);
    });

    /// <summary>
    /// Adds the operation <paramref name="kind"/> with the fields that <paramref name="fields"/> writes.
    /// </summary>
    private void Add(string kind, Action<Utf8JsonWriter> fields) => _operations.Add(writer => {
        writer.WriteStartObject();
        writer.WriteString(WireField.Kind, kind);
        fields(writer);
        writer.WriteEndObject();
    });
}