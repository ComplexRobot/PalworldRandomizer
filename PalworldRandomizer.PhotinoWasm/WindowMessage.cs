namespace PalworldRandomizer.PhotinoWasm;

/// <summary>
/// A message of the page to the window, as the page's script writes it in JSON.
/// </summary>
/// <param name="Kind">What the message asks for or reports.</param>
/// <param name="X">For <see cref="WindowMessageKind.Move"/>, the distance to the right, in CSS pixels.</param>
/// <param name="Y">For <see cref="WindowMessageKind.Move"/>, the distance down, in CSS pixels.</param>
/// <param name="Text">For <see cref="WindowMessageKind.Error"/> and <see cref="WindowMessageKind.Key"/>, the
/// text.</param>
internal sealed record WindowMessage(WindowMessageKind Kind, double? X = null, double? Y = null, string? Text = null);