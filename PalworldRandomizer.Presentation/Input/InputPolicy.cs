namespace PalworldRandomizer.Presentation.Input;

/// <summary>
/// What the shell input would act on at one moment, as data that a renderer elsewhere decides by before it reports an
/// input: which key presses and pointer buttons the shell takes, and which text it drops. The text that follows a key
/// is dropped when the policy names the key press, and when one of <paramref name="TextDroppingModifiers"/> was held
/// with the key and none of <paramref name="TextKeepingModifiers"/> was. Two policies are equal when they name the
/// same in the same order.
/// </summary>
/// <param name="KeyPresses">The key presses that run a command or act on an open pop-up list.</param>
/// <param name="PointerButtons">The pointer buttons that run a command.</param>
/// <param name="TextDroppingModifiers">The modifier keys of which each one drops the text that follows a key.</param>
/// <param name="TextKeepingModifiers">The modifier keys of which each one keeps that text all the same.</param>
public sealed record InputPolicy(IReadOnlyList<KeyPress> KeyPresses, IReadOnlyList<PointerButton> PointerButtons,
    ShellKeyModifiers TextDroppingModifiers, ShellKeyModifiers TextKeepingModifiers) {
    /// <summary>
    /// Whether <paramref name="other"/> names the same as this policy in the same order.
    /// </summary>
    public bool Equals(InputPolicy? other) => other is not null
        && KeyPresses.SequenceEqual(other.KeyPresses)
        && PointerButtons.SequenceEqual(other.PointerButtons)
        && TextDroppingModifiers == other.TextDroppingModifiers
        && TextKeepingModifiers == other.TextKeepingModifiers;

    /// <summary>
    /// A hash code that equal policies share.
    /// </summary>
    public override int GetHashCode() =>
        HashCode.Combine(KeyPresses.Count, PointerButtons.Count, TextDroppingModifiers, TextKeepingModifiers);
}