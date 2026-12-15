namespace PalworldRandomizer.Presentation.Input;

/// <summary>
/// The modifier keys held with a key of the shell's shortcuts, any of them together.
/// </summary>
[Flags]
public enum ShellKeyModifiers {
    /// <summary>
    /// No modifier key.
    /// </summary>
    None = 0,

    /// <summary>
    /// The Ctrl key.
    /// </summary>
    Control = 1,

    /// <summary>
    /// The Shift key.
    /// </summary>
    Shift = 2,

    /// <summary>
    /// The Alt key.
    /// </summary>
    Alt = 4,
}