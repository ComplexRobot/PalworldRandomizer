using System.Runtime.InteropServices.JavaScript;

namespace PalworldRandomizer.Browser;

/// <summary>
/// The functions of the page that .NET calls. <c>PageFunctions.ts</c> defines them. Any thread may call them, and they
/// run on the thread of the page.
/// </summary>
internal static partial class PageFunctions {
    /// <summary>The name of the property that holds the bytes of the icon that <see cref="ReadIcon"/> gives.</summary>
    public const string IconBytes = "Bytes";

    /// <summary>The name under which the page offers its functions.</summary>
    private const string _moduleName = "Page";

    /// <summary>
    /// The number of bytes of the file named <paramref name="name"/> among the picked <paramref name="files"/>. Fails
    /// when the browser no longer finds the file.
    /// </summary>
    [JSImport("FileLength", _moduleName)]
    [return: JSMarshalAs<JSType.Promise<JSType.Number>>]
    public static partial Task<long> FileLength(JSObject files, string name);

    /// <summary>
    /// Fills <paramref name="target"/> with the bytes that start at <paramref name="position"/> of the file named
    /// <paramref name="name"/> among the picked <paramref name="files"/>, and gives how many it read. It reads fewer
    /// only at the end of the file. Fails when the browser does not give the file.
    /// </summary>
    [JSImport("ReadFile", _moduleName)]
    [return: JSMarshalAs<JSType.Promise<JSType.Number>>]
    public static partial Task<int> ReadFile(JSObject files, string name, [JSMarshalAs<JSType.Number>] long position,
        [JSMarshalAs<JSType.MemoryView>] ArraySegment<byte> target);

    /// <summary>
    /// Whether the page holds an icon named <paramref name="name"/>.
    /// </summary>
    [JSImport("HasIcon", _moduleName)]
    [return: JSMarshalAs<JSType.Promise<JSType.Boolean>>]
    public static partial Task<bool> HasIcon(string name);

    /// <summary>
    /// Stores <paramref name="png"/> as the icon named <paramref name="name"/>.
    /// </summary>
    [JSImport("WriteIcon", _moduleName)]
    public static partial Task WriteIcon(string name, [JSMarshalAs<JSType.MemoryView>] ArraySegment<byte> png);

    /// <summary>
    /// An object with the bytes of the icon named <paramref name="name"/> as <see cref="IconBytes"/>, or null when the
    /// page holds no such icon.
    /// </summary>
    [JSImport("ReadIcon", _moduleName)]
    [return: JSMarshalAs<JSType.Promise<JSType.Object>>]
    public static partial Task<JSObject?> ReadIcon(string name);
}