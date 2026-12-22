namespace PalworldRandomizer.Presentation.Wire;

/// <summary>
/// The names of the fields of the messages between presentation and a renderer.
/// </summary>
internal static class WireField {
    /// <summary>
    /// The tag of a message, of an operation or of a report.
    /// </summary>
    public const string Kind = "Kind";

    /// <summary>
    /// The version of the messages that the sender was built with.
    /// </summary>
    public const string Version = "Version";

    /// <summary>
    /// The number of a message among the messages of its kind that its sender sent, from 1 up.
    /// </summary>
    public const string Sequence = "Sequence";

    /// <summary>
    /// The operations of an update, in the order in which a renderer applies them.
    /// </summary>
    public const string Operations = "Operations";

    /// <summary>
    /// The report of a report message.
    /// </summary>
    public const string Report = "Report";

    /// <summary>
    /// A node of a renderer, by its number.
    /// </summary>
    public const string Node = "Node";

    /// <summary>
    /// A list of nodes of a renderer, by their numbers.
    /// </summary>
    public const string Nodes = "Nodes";

    /// <summary>
    /// The node that a window, a button, a row or an entry of a tab strip shows.
    /// </summary>
    public const string Content = "Content";

    /// <summary>
    /// The role of an element, which gives the look of its node.
    /// </summary>
    public const string Role = "Role";

    /// <summary>
    /// The way in which a container puts its children.
    /// </summary>
    public const string Direction = "Direction";

    /// <summary>
    /// Whether a container scrolls along its direction.
    /// </summary>
    public const string Scrolls = "Scrolls";

    /// <summary>
    /// Whether a button is clicked when the pointer presses it, rather than when the pointer releases it.
    /// </summary>
    public const string ActivatesOnPress = "ActivatesOnPress";

    /// <summary>
    /// The button node that a pop-up opens under.
    /// </summary>
    public const string Button = "Button";

    /// <summary>
    /// The pop-up list node that a pop-up holds.
    /// </summary>
    public const string List = "List";

    /// <summary>
    /// The edge of its button that a pop-up lines up with.
    /// </summary>
    public const string Alignment = "Alignment";

    /// <summary>
    /// The node that a tab strip shows before its first tab.
    /// </summary>
    public const string Leading = "Leading";

    /// <summary>
    /// The node that a tab strip shows at the right end of its first row.
    /// </summary>
    public const string Trailing = "Trailing";

    /// <summary>
    /// The title of a window.
    /// </summary>
    public const string Title = "Title";

    /// <summary>
    /// The children of a container, each with whether it fills.
    /// </summary>
    public const string Children = "Children";

    /// <summary>
    /// Whether a child takes the free space of its container.
    /// </summary>
    public const string Fills = "Fills";

    /// <summary>
    /// The rows of a pop-up list.
    /// </summary>
    public const string Rows = "Rows";

    /// <summary>
    /// The entries of a tab strip.
    /// </summary>
    public const string Entries = "Entries";

    /// <summary>
    /// Whether an entry of a tab strip is the entry of the selected tab.
    /// </summary>
    public const string Selected = "Selected";

    /// <summary>
    /// The text of a text node or of a text box.
    /// </summary>
    public const string Text = "Text";

    /// <summary>
    /// The character of a symbol.
    /// </summary>
    public const string Character = "Character";

    /// <summary>
    /// The name of a picture, such as <c>Flags/DE.png</c>, or the name by which assistive technology calls a node.
    /// </summary>
    public const string Name = "Name";

    /// <summary>
    /// The text that a text box shows while it is empty.
    /// </summary>
    public const string Placeholder = "Placeholder";

    /// <summary>
    /// Whether a pop-up is open.
    /// </summary>
    public const string Open = "Open";

    /// <summary>
    /// Whether a node is shown.
    /// </summary>
    public const string Shown = "Shown";

    /// <summary>
    /// Whether a node takes input.
    /// </summary>
    public const string Enabled = "Enabled";

    /// <summary>
    /// The places of the entries of a tab strip.
    /// </summary>
    public const string Places = "Places";

    /// <summary>
    /// The distance of a place or a point from the left side of a tab strip.
    /// </summary>
    public const string Left = "Left";

    /// <summary>
    /// The distance of a place or a point from the top of a tab strip.
    /// </summary>
    public const string Top = "Top";

    /// <summary>
    /// A width.
    /// </summary>
    public const string Width = "Width";

    /// <summary>
    /// A height.
    /// </summary>
    public const string Height = "Height";

    /// <summary>
    /// The left side of the node at the right end of the first row of a tab strip.
    /// </summary>
    public const string TrailingLeft = "TrailingLeft";

    /// <summary>
    /// The room for the window buttons at the left end of the first row of a tab strip.
    /// </summary>
    public const string WindowButtonsLeft = "WindowButtonsLeft";

    /// <summary>
    /// The room for the window buttons at the right end of the first row of a tab strip.
    /// </summary>
    public const string WindowButtonsRight = "WindowButtonsRight";

    /// <summary>
    /// The width of the node before the first tab of a tab strip.
    /// </summary>
    public const string LeadingWidth = "LeadingWidth";

    /// <summary>
    /// The width of the node at the right end of the first row of a tab strip.
    /// </summary>
    public const string TrailingWidth = "TrailingWidth";

    /// <summary>
    /// A button of a mouse or another pointer.
    /// </summary>
    public const string PointerButton = "PointerButton";

    /// <summary>
    /// The number of a press in a row of presses at one point.
    /// </summary>
    public const string ClickCount = "ClickCount";

    /// <summary>
    /// Whether the left button of the pointer is down.
    /// </summary>
    public const string LeftButtonDown = "LeftButtonDown";

    /// <summary>
    /// A key of the keyboard.
    /// </summary>
    public const string Key = "Key";

    /// <summary>
    /// The modifier keys held with a key, each once.
    /// </summary>
    public const string Modifiers = "Modifiers";

    /// <summary>
    /// Whether the renderer canceled the default action of the browser event that a report tells of.
    /// </summary>
    public const string DefaultCanceled = "DefaultCanceled";

    /// <summary>
    /// The key presses that an input policy names, each a key with its modifier keys.
    /// </summary>
    public const string KeyPresses = "KeyPresses";

    /// <summary>
    /// The pointer buttons that an input policy names, each once.
    /// </summary>
    public const string PointerButtons = "PointerButtons";

    /// <summary>
    /// The modifier keys of which each one drops the text that follows a key.
    /// </summary>
    public const string TextDroppingModifiers = "TextDroppingModifiers";

    /// <summary>
    /// The modifier keys of which each one keeps the text that follows a key all the same.
    /// </summary>
    public const string TextKeepingModifiers = "TextKeepingModifiers";
}