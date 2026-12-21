namespace PalworldRandomizer.PhotinoWasm;

/// <summary>
/// A message of the page to the window, as the page's script writes it in JSON.
/// </summary>
/// <param name="Kind">What the message asks for or reports.</param>
/// <param name="Right">For <see cref="WindowMessageKind.Move"/>, the distance to the right, in CSS pixels.</param>
/// <param name="Down">For <see cref="WindowMessageKind.Move"/>, the distance down, in CSS pixels.</param>
/// <param name="Text">For <see cref="WindowMessageKind.Error"/> and <see cref="WindowMessageKind.Key"/>, the
/// text.</param>
internal sealed record WindowMessage(WindowMessageKind Kind, double? Right = null, double? Down = null,
    string? Text = null);