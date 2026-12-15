using PalworldRandomizer.Presentation.Input;

namespace PalworldRandomizer.Linux;

/// <summary>
/// Hands the keys that a window receives, with their modifiers, and the side buttons of the mouse pressed over it to
/// presentation's <see cref="IShellInput"/>. It listens in GTK's capture phase, so that a key reaches it wherever the
/// focus is, also when nothing has it, and before the focused widget sees it. A key or side button for which a command
/// ran goes no further, so that no widget acts on it and no text field takes its character. Any other passes on.
/// </summary>
internal static class ShellInputHook {
    /// <summary>
    /// GTK's number of the side button of the mouse that goes back.
    /// </summary>
    private const uint BackButtonNumber = 8;

    /// <summary>
    /// GTK's number of the side button of the mouse that goes forward.
    /// </summary>
    private const uint ForwardButtonNumber = 9;

    /// <summary>
    /// GTK's key values of the keys that the shell input takes, each with its name in presentation. GTK gives the key
    /// value that Shift and Caps Lock make, so a letter appears in both cases and the Tab key also in its form with
    /// Shift.
    /// </summary>
    private static readonly IReadOnlyDictionary<uint, ShellKey> Keys = new Dictionary<uint, ShellKey> {
        [Gdk.Constants.KEY_t] = ShellKey.LetterT,
        [Gdk.Constants.KEY_T] = ShellKey.LetterT,
        [Gdk.Constants.KEY_w] = ShellKey.LetterW,
        [Gdk.Constants.KEY_W] = ShellKey.LetterW,
        [Gdk.Constants.KEY_Tab] = ShellKey.Tab,
        [Gdk.Constants.KEY_ISO_Left_Tab] = ShellKey.Tab,
        [Gdk.Constants.KEY_Left] = ShellKey.Left,
        [Gdk.Constants.KEY_Right] = ShellKey.Right,
        [Gdk.Constants.KEY_Back] = ShellKey.BrowserBack,
        [Gdk.Constants.KEY_Forward] = ShellKey.BrowserForward,
        [Gdk.Constants.KEY_1] = ShellKey.Digit1,
        [Gdk.Constants.KEY_2] = ShellKey.Digit2,
        [Gdk.Constants.KEY_3] = ShellKey.Digit3,
        [Gdk.Constants.KEY_4] = ShellKey.Digit4,
        [Gdk.Constants.KEY_5] = ShellKey.Digit5,
        [Gdk.Constants.KEY_6] = ShellKey.Digit6,
        [Gdk.Constants.KEY_7] = ShellKey.Digit7,
        [Gdk.Constants.KEY_8] = ShellKey.Digit8,
        [Gdk.Constants.KEY_9] = ShellKey.Digit9,
    };

    /// <summary>
    /// GTK's flags of the modifier keys that the shell input takes, each with its name in presentation.
    /// </summary>
    private static readonly IReadOnlyDictionary<Gdk.ModifierType, ShellKeyModifiers> Modifiers =
        new Dictionary<Gdk.ModifierType, ShellKeyModifiers> {
            [Gdk.ModifierType.ControlMask] = ShellKeyModifiers.Control,
            [Gdk.ModifierType.ShiftMask] = ShellKeyModifiers.Shift,
            [Gdk.ModifierType.AltMask] = ShellKeyModifiers.Alt,
        };

    /// <summary>
    /// GTK's numbers of the side buttons of the mouse, each with its name in presentation.
    /// </summary>
    private static readonly IReadOnlyDictionary<uint, PointerButton> SideButtons =
        new Dictionary<uint, PointerButton> {
            [BackButtonNumber] = PointerButton.Back,
            [ForwardButtonNumber] = PointerButton.Forward,
        };

    /// <summary>
    /// Hands the keys and the side buttons of the mouse that <paramref name="window"/> receives to
    /// <paramref name="shellInput"/>.
    /// </summary>
    public static void Attach(Gtk.Window window, IShellInput shellInput) {
        var keyController = Gtk.EventControllerKey.New();
        keyController.SetPropagationPhase(Gtk.PropagationPhase.Capture);
        keyController.OnKeyPressed += (_, press) => HandleKey(shellInput, press.Keyval, press.State);
        window.AddController(keyController);
        SideButtons.ToList().ForEach(sideButton =>
            window.AddController(SideButtonGesture(shellInput, sideButton.Key, sideButton.Value)));
    }

    /// <summary>
    /// Hands the key of <paramref name="keyValue"/> with the modifiers of <paramref name="state"/> to
    /// <paramref name="shellInput"/> when the shell input takes that key, and returns whether a command ran. GTK hands
    /// the key on only when this returns false.
    /// </summary>
    private static bool HandleKey(IShellInput shellInput, uint keyValue, Gdk.ModifierType state) =>
        Keys.TryGetValue(keyValue, out ShellKey key) && shellInput.HandleKey(key, ModifiersOf(state));

    /// <summary>
    /// The names in presentation of the modifier keys that <paramref name="state"/> holds, of those the shell input
    /// takes.
    /// </summary>
    private static ShellKeyModifiers ModifiersOf(Gdk.ModifierType state) => Modifiers
        .Where(modifier => state.HasFlag(modifier.Key))
        .Aggregate(ShellKeyModifiers.None, (modifiers, modifier) => modifiers | modifier.Value);

    /// <summary>
    /// A gesture in GTK's capture phase that hands each press of the mouse button with GTK's number
    /// <paramref name="buttonNumber"/> to <paramref name="shellInput"/> as <paramref name="button"/>.
    /// </summary>
    private static Gtk.GestureClick SideButtonGesture(IShellInput shellInput, uint buttonNumber, PointerButton button) {
        var gesture = Gtk.GestureClick.New();
        gesture.SetButton(buttonNumber);
        gesture.SetPropagationPhase(Gtk.PropagationPhase.Capture);
        gesture.OnPressed += (pressedGesture, _) => HandleSideButton(pressedGesture, shellInput, button);
        return gesture;
    }

    /// <summary>
    /// Hands <paramref name="button"/> to <paramref name="shellInput"/>, and claims the press for
    /// <paramref name="gesture"/> when a command ran, so that GTK hands it to no other gesture or widget.
    /// </summary>
    private static void HandleSideButton(Gtk.GestureClick gesture, IShellInput shellInput, PointerButton button) {
        if (shellInput.HandleButton(button)) {
            gesture.SetState(Gtk.EventSequenceState.Claimed);
        }
    }
}