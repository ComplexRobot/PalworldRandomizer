namespace PalworldRandomizer.Presentation.Input;

/// <summary>
/// The keys that a UI reports to the shell input, each key that the shell input acts on by its own name and every
/// other key as <see cref="Other"/>.
/// </summary>
public enum ShellKey {
    /// <summary>
    /// The letter T.
    /// </summary>
    LetterT,

    /// <summary>
    /// The letter W.
    /// </summary>
    LetterW,

    /// <summary>
    /// The Tab key.
    /// </summary>
    Tab,

    /// <summary>
    /// The left arrow key.
    /// </summary>
    Left,

    /// <summary>
    /// The right arrow key.
    /// </summary>
    Right,

    /// <summary>
    /// The up arrow key.
    /// </summary>
    Up,

    /// <summary>
    /// The down arrow key.
    /// </summary>
    Down,

    /// <summary>
    /// The browser back key of a keyboard.
    /// </summary>
    BrowserBack,

    /// <summary>
    /// The browser forward key of a keyboard.
    /// </summary>
    BrowserForward,

    /// <summary>
    /// The digit 1 of the top row.
    /// </summary>
    Digit1,

    /// <summary>
    /// The digit 2 of the top row.
    /// </summary>
    Digit2,

    /// <summary>
    /// The digit 3 of the top row.
    /// </summary>
    Digit3,

    /// <summary>
    /// The digit 4 of the top row.
    /// </summary>
    Digit4,

    /// <summary>
    /// The digit 5 of the top row.
    /// </summary>
    Digit5,

    /// <summary>
    /// The digit 6 of the top row.
    /// </summary>
    Digit6,

    /// <summary>
    /// The digit 7 of the top row.
    /// </summary>
    Digit7,

    /// <summary>
    /// The digit 8 of the top row.
    /// </summary>
    Digit8,

    /// <summary>
    /// The digit 9 of the top row.
    /// </summary>
    Digit9,

    /// <summary>
    /// The Escape key.
    /// </summary>
    Escape,

    /// <summary>
    /// The key of the opening square bracket, [ on a US keyboard.
    /// </summary>
    OpenBracket,

    /// <summary>
    /// The key of the closing square bracket, ] on a US keyboard.
    /// </summary>
    CloseBracket,

    /// <summary>
    /// Any key that has no other name here.
    /// </summary>
    Other,
}