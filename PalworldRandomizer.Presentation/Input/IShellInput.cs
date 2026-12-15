namespace PalworldRandomizer.Presentation.Input;

/// <summary>
/// Turns the keys and the side buttons of the mouse that a UI reports into the commands of the shell and of the
/// history of its selected tab's page, and into the moves of the keyboard focus in an open pop-up list and its closing.
/// </summary>
public interface IShellInput {
    /// <summary>
    /// Takes a press of <paramref name="key"/> with <paramref name="modifiers"/> held, and returns whether a command
    /// ran or an open pop-up list took it.
    /// </summary>
    bool HandleKey(ShellKey key, ShellKeyModifiers modifiers);

    /// <summary>
    /// Takes a press of <paramref name="button"/>, and returns whether a command ran for it.
    /// </summary>
    bool HandleButton(PointerButton button);
}