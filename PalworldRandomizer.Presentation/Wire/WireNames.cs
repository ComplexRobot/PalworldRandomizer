using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Input;

namespace PalworldRandomizer.Presentation.Wire;

/// <summary>
/// The names that the messages between presentation and a renderer give the values of presentation's enums: the name
/// of each value in C#.
/// </summary>
internal static class WireNames {
    /// <summary>
    /// The names of the looks of the elements.
    /// </summary>
    public static EnumNames<ElementRole> Roles { get; } = new(new Dictionary<ElementRole, string> {
        [ElementRole.Plain] = nameof(ElementRole.Plain),
        [ElementRole.AppIcon] = nameof(ElementRole.AppIcon),
        [ElementRole.Flag] = nameof(ElementRole.Flag),
        [ElementRole.SmallSymbol] = nameof(ElementRole.SmallSymbol),
        [ElementRole.LargeSymbol] = nameof(ElementRole.LargeSymbol),
        [ElementRole.Mark] = nameof(ElementRole.Mark),
        [ElementRole.FlatButton] = nameof(ElementRole.FlatButton),
        [ElementRole.SmallFlatButton] = nameof(ElementRole.SmallFlatButton),
        [ElementRole.LargeButton] = nameof(ElementRole.LargeButton),
        [ElementRole.Tab] = nameof(ElementRole.Tab),
        [ElementRole.StripButton] = nameof(ElementRole.StripButton),
        [ElementRole.WindowButtons] = nameof(ElementRole.WindowButtons),
        [ElementRole.WindowButton] = nameof(ElementRole.WindowButton),
        [ElementRole.Toolbar] = nameof(ElementRole.Toolbar),
        [ElementRole.TitleRow] = nameof(ElementRole.TitleRow),
        [ElementRole.Badge] = nameof(ElementRole.Badge),
        [ElementRole.Caption] = nameof(ElementRole.Caption),
        [ElementRole.Paragraph] = nameof(ElementRole.Paragraph),
        [ElementRole.Strong] = nameof(ElementRole.Strong),
        [ElementRole.Heading] = nameof(ElementRole.Heading),
        [ElementRole.Description] = nameof(ElementRole.Description),
        [ElementRole.PageTitle] = nameof(ElementRole.PageTitle),
        [ElementRole.PageColumn] = nameof(ElementRole.PageColumn),
        [ElementRole.StatusBar] = nameof(ElementRole.StatusBar),
        [ElementRole.ToastStack] = nameof(ElementRole.ToastStack),
        [ElementRole.Toast] = nameof(ElementRole.Toast),
    });

    /// <summary>
    /// The names of the ways in which a container puts its children.
    /// </summary>
    public static EnumNames<ContainerDirection> Directions { get; } = new(new Dictionary<ContainerDirection, string> {
        [ContainerDirection.Horizontal] = nameof(ContainerDirection.Horizontal),
        [ContainerDirection.Vertical] = nameof(ContainerDirection.Vertical),
        [ContainerDirection.Layers] = nameof(ContainerDirection.Layers),
    });

    /// <summary>
    /// The names of the edges of its button that a pop-up lines up with.
    /// </summary>
    public static EnumNames<PopUpAlignment> Alignments { get; } = new(new Dictionary<PopUpAlignment, string> {
        [PopUpAlignment.Left] = nameof(PopUpAlignment.Left),
        [PopUpAlignment.Right] = nameof(PopUpAlignment.Right),
    });

    /// <summary>
    /// The names of the keys that a renderer reports to the shell input.
    /// </summary>
    public static EnumNames<ShellKey> Keys { get; } = new(new Dictionary<ShellKey, string> {
        [ShellKey.LetterT] = nameof(ShellKey.LetterT),
        [ShellKey.LetterW] = nameof(ShellKey.LetterW),
        [ShellKey.Tab] = nameof(ShellKey.Tab),
        [ShellKey.Left] = nameof(ShellKey.Left),
        [ShellKey.Right] = nameof(ShellKey.Right),
        [ShellKey.Up] = nameof(ShellKey.Up),
        [ShellKey.Down] = nameof(ShellKey.Down),
        [ShellKey.BrowserBack] = nameof(ShellKey.BrowserBack),
        [ShellKey.BrowserForward] = nameof(ShellKey.BrowserForward),
        [ShellKey.Digit1] = nameof(ShellKey.Digit1),
        [ShellKey.Digit2] = nameof(ShellKey.Digit2),
        [ShellKey.Digit3] = nameof(ShellKey.Digit3),
        [ShellKey.Digit4] = nameof(ShellKey.Digit4),
        [ShellKey.Digit5] = nameof(ShellKey.Digit5),
        [ShellKey.Digit6] = nameof(ShellKey.Digit6),
        [ShellKey.Digit7] = nameof(ShellKey.Digit7),
        [ShellKey.Digit8] = nameof(ShellKey.Digit8),
        [ShellKey.Digit9] = nameof(ShellKey.Digit9),
        [ShellKey.Escape] = nameof(ShellKey.Escape),
        [ShellKey.OpenBracket] = nameof(ShellKey.OpenBracket),
        [ShellKey.CloseBracket] = nameof(ShellKey.CloseBracket),
        [ShellKey.Other] = nameof(ShellKey.Other),
    });

    /// <summary>
    /// The names of the modifier keys, each one alone.
    /// </summary>
    public static EnumNames<ShellKeyModifiers> Modifiers { get; } = new(new Dictionary<ShellKeyModifiers, string> {
        [ShellKeyModifiers.Control] = nameof(ShellKeyModifiers.Control),
        [ShellKeyModifiers.Shift] = nameof(ShellKeyModifiers.Shift),
        [ShellKeyModifiers.Alt] = nameof(ShellKeyModifiers.Alt),
        [ShellKeyModifiers.Command] = nameof(ShellKeyModifiers.Command),
    });

    /// <summary>
    /// The names of the pointer buttons.
    /// </summary>
    public static EnumNames<PointerButton> PointerButtons { get; } = new(new Dictionary<PointerButton, string> {
        [PointerButton.Left] = nameof(PointerButton.Left),
        [PointerButton.Middle] = nameof(PointerButton.Middle),
        [PointerButton.Right] = nameof(PointerButton.Right),
        [PointerButton.Back] = nameof(PointerButton.Back),
        [PointerButton.Forward] = nameof(PointerButton.Forward),
    });
}