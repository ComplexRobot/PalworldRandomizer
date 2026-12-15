using Avalonia.Controls;
using Avalonia.Input;
using Avalonia.Interactivity;
using PalworldRandomizer.Presentation.Input;

namespace PalworldRandomizer.Avalonia;

/// <summary>
/// Hands each key and mouse button pressed in the top level that holds a control to an <see cref="IShellInput"/>,
/// turned into its names. It listens in the tunnel phase, so that a key reaches the shell input wherever the focus is,
/// also when nothing has it, and before the focused control sees it. It marks a press as handled only when the shell
/// input ran a command for it, and swallows the text input that a platform raises after such a key, so that no focused
/// text box takes its character. It leaves <see cref="TopLevel.BackRequested"/> alone.
/// </summary>
public sealed class ShellInputHandler {
    /// <summary>
    /// The shell input's name of each key it has a name for.
    /// </summary>
    private static readonly IReadOnlyDictionary<Key, ShellKey> KeyNames = new Dictionary<Key, ShellKey> {
        [Key.T] = ShellKey.LetterT,
        [Key.W] = ShellKey.LetterW,
        [Key.Tab] = ShellKey.Tab,
        [Key.Left] = ShellKey.Left,
        [Key.Right] = ShellKey.Right,
        [Key.BrowserBack] = ShellKey.BrowserBack,
        [Key.BrowserForward] = ShellKey.BrowserForward,
        [Key.D1] = ShellKey.Digit1,
        [Key.D2] = ShellKey.Digit2,
        [Key.D3] = ShellKey.Digit3,
        [Key.D4] = ShellKey.Digit4,
        [Key.D5] = ShellKey.Digit5,
        [Key.D6] = ShellKey.Digit6,
        [Key.D7] = ShellKey.Digit7,
        [Key.D8] = ShellKey.Digit8,
        [Key.D9] = ShellKey.Digit9
    };

    /// <summary>
    /// The shell input's name of each modifier key it has a name for.
    /// </summary>
    private static readonly IReadOnlyDictionary<KeyModifiers, ShellKeyModifiers> ModifierNames =
        new Dictionary<KeyModifiers, ShellKeyModifiers> {
            [KeyModifiers.Control] = ShellKeyModifiers.Control,
            [KeyModifiers.Shift] = ShellKeyModifiers.Shift,
            [KeyModifiers.Alt] = ShellKeyModifiers.Alt
        };

    /// <summary>
    /// The shell input's name of each mouse button, by the change of the pointer that its press makes.
    /// </summary>
    private static readonly IReadOnlyDictionary<PointerUpdateKind, PointerButton> ButtonNames =
        new Dictionary<PointerUpdateKind, PointerButton> {
            [PointerUpdateKind.LeftButtonPressed] = PointerButton.Left,
            [PointerUpdateKind.MiddleButtonPressed] = PointerButton.Middle,
            [PointerUpdateKind.RightButtonPressed] = PointerButton.Right,
            [PointerUpdateKind.XButton1Pressed] = PointerButton.Back,
            [PointerUpdateKind.XButton2Pressed] = PointerButton.Forward
        };

    /// <summary>
    /// The shell input that takes the presses.
    /// </summary>
    private readonly IShellInput input;

    /// <summary>
    /// The top level the handler listens on, while the control is in one.
    /// </summary>
    private TopLevel? topLevel;

    /// <summary>
    /// Whether the shell input ran a command for the last key pressed, whose text input is still to be swallowed.
    /// </summary>
    private bool shortcutTextPending;

    /// <summary>
    /// Listens on the top level of <paramref name="control"/> for as long as the control is in one, and hands the
    /// presses to <paramref name="input"/>.
    /// </summary>
    public ShellInputHandler(Control control, IShellInput input) {
        this.input = input;
        control.AttachedToVisualTree += (_, _) => ListenOn(TopLevel.GetTopLevel(control));
        control.DetachedFromVisualTree += (_, _) => ListenOn(null);
        ListenOn(TopLevel.GetTopLevel(control));
    }

    /// <summary>
    /// Stops listening on the top level of before and listens on <paramref name="newTopLevel"/>, if any.
    /// </summary>
    private void ListenOn(TopLevel? newTopLevel) {
        topLevel?.RemoveHandler(InputElement.KeyDownEvent, OnKeyDown);
        topLevel?.RemoveHandler(InputElement.TextInputEvent, OnTextInput);
        topLevel?.RemoveHandler(InputElement.PointerPressedEvent, OnPointerPressed);
        topLevel = newTopLevel;
        topLevel?.AddHandler(InputElement.KeyDownEvent, OnKeyDown, RoutingStrategies.Tunnel);
        topLevel?.AddHandler(InputElement.TextInputEvent, OnTextInput, RoutingStrategies.Tunnel);
        topLevel?.AddHandler(InputElement.PointerPressedEvent, OnPointerPressed, RoutingStrategies.Tunnel);
    }

    /// <summary>
    /// Hands <paramref name="press"/> to the shell input when it has a name for the key, and marks the press as
    /// handled when a command ran for it.
    /// </summary>
    private void OnKeyDown(object? sender, KeyEventArgs press) {
        shortcutTextPending = KeyNames.TryGetValue(press.Key, out ShellKey key)
            && input.HandleKey(key, ModifierNamesOf(press.KeyModifiers));
        press.Handled |= shortcutTextPending;
    }

    /// <summary>
    /// Marks <paramref name="text"/> as handled when it follows a key that the shell input ran a command for.
    /// </summary>
    private void OnTextInput(object? sender, TextInputEventArgs text) {
        text.Handled |= shortcutTextPending;
        shortcutTextPending = false;
    }

    /// <summary>
    /// Hands the mouse button that <paramref name="press"/> pressed to the shell input when it has a name for the
    /// button, and marks the press as handled when a command ran for it.
    /// </summary>
    private void OnPointerPressed(object? sender, PointerPressedEventArgs press) =>
        press.Handled |= ButtonNames.TryGetValue(press.GetCurrentPoint(null).Properties.PointerUpdateKind,
            out PointerButton button) && input.HandleButton(button);

    /// <summary>
    /// The shell input's names of the modifier keys in <paramref name="modifiers"/> that it has a name for.
    /// </summary>
    private static ShellKeyModifiers ModifierNamesOf(KeyModifiers modifiers) => ModifierNames
        .Where(pair => modifiers.HasFlag(pair.Key))
        .Aggregate(ShellKeyModifiers.None, (names, pair) => names | pair.Value);
}