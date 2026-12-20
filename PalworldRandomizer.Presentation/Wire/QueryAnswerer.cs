using PalworldRandomizer.Presentation.Input;

namespace PalworldRandomizer.Presentation.Wire;

/// <summary>
/// Answers the queries that a renderer sends about a browser event whose default action it must cancel, or not,
/// before the event's handler returns: a key press, the text input after it and a press of a pointer button. A renderer
/// sends each query in a call that returns the decision, so that no later message is needed and no handler waits for
/// another turn of its event loop. The decision is whether the renderer cancels the default action, which is whether
/// the shell input took the key, dropped the text or ran a command for the button. A query that fails a check is
/// rejected before the shell input takes anything.
/// </summary>
public static class QueryAnswerer {
    /// <summary>
    /// The tag of the query about a key press.
    /// </summary>
    private const string _keyPressedKind = "KeyPressed";

    /// <summary>
    /// The tag of the query about the text input after a key press.
    /// </summary>
    private const string _textInputKind = "TextInput";

    /// <summary>
    /// The tag of the query about a press of a pointer button.
    /// </summary>
    private const string _pointerButtonPressedKind = "PointerButtonPressed";

    /// <summary>
    /// The reader of each kind of query by its tag, which checks the query's values and returns the call that asks the
    /// shell input.
    /// </summary>
    private static readonly IReadOnlyDictionary<string, Func<WireObject, Func<IShellInput, bool>>> _readers =
        new Dictionary<string, Func<WireObject, Func<IShellInput, bool>>> {
            [_keyPressedKind] = ReadKeyPressed,
            [_textInputKind] = static _ => static input => input.HandleTextInput(),
            [_pointerButtonPressedKind] = ReadPointerButtonPressed,
        };

    /// <summary>
    /// The text of the decision on <paramref name="query"/>, the text of a query message, once the whole message passed
    /// every check: whether the renderer cancels the default action, by what <paramref name="input"/> returned.
    /// </summary>
    /// <exception cref="InvalidDataException">
    /// The message failed a check. Nothing reached <paramref name="input"/>.
    /// </exception>
    public static string Answer(string query, IShellInput input) {
        bool cancelsDefault = WireObject.Parse(query, ReadMessage)(input);
        return MessageText.Write(WireTag.Decision,
            writer => writer.WriteBoolean(WireField.CancelsDefault, cancelsDefault));
    }

    /// <summary>
    /// The call that asks the shell input the query of the query message <paramref name="message"/>.
    /// </summary>
    private static Func<IShellInput, bool> ReadMessage(WireObject message) {
        message.Expect(WireField.Kind, WireTag.Query);
        message.ExpectVersion();
        return message.Tagged(WireField.Query, _readers);
    }

    /// <summary>
    /// The call that hands the shell input the key press of <paramref name="query"/>, with its modifier keys together.
    /// </summary>
    private static Func<IShellInput, bool> ReadKeyPressed(WireObject query) {
        ShellKey key = query.Choice(WireField.Key, WireNames.Keys);
        ShellKeyModifiers modifiers = query.Choices(WireField.Modifiers, WireNames.Modifiers)
            .Aggregate(ShellKeyModifiers.None, static (held, modifier) => held | modifier);
        return input => input.HandleKey(key, modifiers);
    }

    /// <summary>
    /// The call that hands the shell input the press of a pointer button of <paramref name="query"/>.
    /// </summary>
    private static Func<IShellInput, bool> ReadPointerButtonPressed(WireObject query) {
        PointerButton button = query.Choice(WireField.PointerButton, WireNames.PointerButtons);
        return input => input.HandleButton(button);
    }
}