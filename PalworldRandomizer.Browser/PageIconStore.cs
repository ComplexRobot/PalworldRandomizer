using PalworldRandomizer.Core.Serializer;

namespace PalworldRandomizer.Browser;

/// <summary>
/// Keeps each icon in the database of the browser, or in the memory of the page while the browser lets the page keep
/// nothing.
/// </summary>
internal sealed class PageIconStore : IIconStore {
    /// <inheritdoc/>
    public bool Exists(string name) => PageFunctions.HasIcon(name).GetAwaiter().GetResult();

    /// <inheritdoc/>
    public void Write(string name, byte[] png) => PageFunctions.WriteIcon(name, png).GetAwaiter().GetResult();
}