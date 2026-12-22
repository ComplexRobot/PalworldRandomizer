namespace PalworldRandomizer.Presentation.Input;

/// <summary>
/// Turns the keys and the side buttons of the mouse that a UI reports into the commands of the shell and of the
/// history of its selected tab's page, and into the moves of the keyboard focus in an open pop-up list and its closing.
/// It also decides whether the text that a platform raises after a key reaches the focused control, and publishes as
/// <see cref="Policy"/> what it would decide right now, for a renderer that cannot wait for its answer.
/// </summary>
public interface IShellInput {
    /// <summary>
    /// Raised on the thread that made the change when <see cref="Policy"/> changed.
    /// </summary>
    event EventHandler? PolicyChanged;

    /// <summary>
    /// What this shell input would act on right now: <see cref="HandleKey"/> takes exactly the key presses it names,
    /// <see cref="HandleButton"/> runs a command for exactly its buttons, and <see cref="HandleTextInput"/> drops text
    /// by its rule.
    /// </summary>
    InputPolicy Policy { get; }

    /// <summary>
    /// Takes a press of <paramref name="key"/> with <paramref name="modifiers"/> held, and returns whether a command
    /// ran or an open pop-up list took it. A UI hands over every key it reports, a key without a name of its own as
    /// <see cref="ShellKey.Other"/>, so that <see cref="HandleTextInput"/> judges the text after each key.
    /// </summary>
    bool HandleKey(ShellKey key, ShellKeyModifiers modifiers);

    /// <summary>
    /// Takes the text input that a platform raises after the last key that <see cref="HandleKey"/> took, and returns
    /// whether the shell drops it, so that the focused control must not take it. It drops the text after a key that ran
    /// a command or that an open list took, and after any key held with Control or Command unless Alt is held too.
    /// </summary>
    bool HandleTextInput();

    /// <summary>
    /// Takes a press of <paramref name="button"/>, and returns whether a command ran for it.
    /// </summary>
    bool HandleButton(PointerButton button);
}