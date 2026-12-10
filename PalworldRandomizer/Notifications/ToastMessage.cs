using System.Runtime.CompilerServices;

namespace PalworldRandomizer.Notifications;

/// <summary>
/// One toast notification. An important one stays until the user closes it.
/// </summary>
public sealed record ToastMessage(string Title, string Text, bool Important) {
    /// <summary>
    /// Tells whether <paramref name="other"/> is this toast. Two toasts with the same values are not equal.
    /// </summary>
    public bool Equals(ToastMessage? other) => ReferenceEquals(this, other);

    /// <summary>
    /// Returns a hash code of this toast's identity, which matches <see cref="Equals(ToastMessage?)"/>.
    /// </summary>
    public override int GetHashCode() => RuntimeHelpers.GetHashCode(this);
}