namespace PalworldRandomizer.Photino;

/// <summary>
/// The answer to a request of the page.
/// </summary>
/// <param name="Content">The bytes of the answer.</param>
/// <param name="ContentType">The type of the content.</param>
internal sealed record PageFile(Stream Content, string ContentType);