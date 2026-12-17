using System.Windows;
using System.Windows.Input;
using PalworldRandomizer.Presentation.Input;

namespace PalworldRandomizer.Wpf;

/// <summary>
/// Hands each key and mouse button pressed in a window to an <see cref="IShellInput"/>, turned into its names, and
/// each text input that follows a key. It listens before the element under the pointer or with the focus sees the
/// press, and marks the press as handled only when the shell input ran a command for it, and a text input when the
/// shell input drops it.
/// </summary>
internal static class ShellInputHandler {
    /// <summary>
    /// The shell input's name of each key it has a name for.
    /// </summary>
    private static readonly IReadOnlyDictionary<Key, ShellKey> _keyNames = new Dictionary<Key, ShellKey> {
        [Key.T] = ShellKey.LetterT,
        [Key.W] = ShellKey.LetterW,
        [Key.Tab] = ShellKey.Tab,
        [Key.Left] = ShellKey.Left,
        [Key.Right] = ShellKey.Right,
        [Key.Up] = ShellKey.Up,
        [Key.Down] = ShellKey.Down,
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
        [Key.D9] = ShellKey.Digit9,
        [Key.Escape] = ShellKey.Escape,
        [Key.OemOpenBrackets] = ShellKey.OpenBracket,
        [Key.OemCloseBrackets] = ShellKey.CloseBracket,
    };

    /// <summary>
    /// The shell input's name of each modifier key it has a name for.
    /// </summary>
    private static readonly IReadOnlyDictionary<ModifierKeys, ShellKeyModifiers> _modifierNames =
        new Dictionary<ModifierKeys, ShellKeyModifiers> {
            [ModifierKeys.Control] = ShellKeyModifiers.Control,
            [ModifierKeys.Shift] = ShellKeyModifiers.Shift,
            [ModifierKeys.Alt] = ShellKeyModifiers.Alt,
            [ModifierKeys.Windows] = ShellKeyModifiers.Command,
        };

    /// <summary>
    /// Hands the keys, text inputs and mouse buttons of <paramref name="window"/> to <paramref name="input"/> from now
    /// on, a key that the shell input has no name for as <see cref="ShellKey.Other"/>.
    /// </summary>
    public static void Attach(Window window, IShellInput input) {
        window.PreviewKeyDown += (_, press) => press.Handled |= input.HandleKey(
            _keyNames.GetValueOrDefault(KeyOf(press), ShellKey.Other), ModifierNamesOf(press.KeyboardDevice.Modifiers));
        window.PreviewTextInput += (_, text) => text.Handled |= input.HandleTextInput();
        window.PreviewMouseDown += (_, press) => press.Handled |=
            PointerButtonNames.ByMouseButton.TryGetValue(press.ChangedButton, out PointerButton button)
            && input.HandleButton(button);
    }

    /// <summary>
    /// The key of <paramref name="press"/>, also when Alt is held and WPF reports it as a system key.
    /// </summary>
    private static Key KeyOf(KeyEventArgs press) => press.Key == Key.System ? press.SystemKey : press.Key;

    /// <summary>
    /// The shell input's names of the modifier keys in <paramref name="modifiers"/> that it has a name for.
    /// </summary>
    private static ShellKeyModifiers ModifierNamesOf(ModifierKeys modifiers) => _modifierNames
        .Where(pair => modifiers.HasFlag(pair.Key))
        .Aggregate(ShellKeyModifiers.None, (names, pair) => names | pair.Value);
}