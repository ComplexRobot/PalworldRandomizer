namespace PalworldRandomizer.Presentation.Input;

/// <summary>
/// A press of a key together with the modifier keys held with it.
/// </summary>
/// <param name="Key">The key.</param>
/// <param name="Modifiers">The modifier keys held with it, and no others.</param>
public readonly record struct KeyPress(ShellKey Key, ShellKeyModifiers Modifiers);