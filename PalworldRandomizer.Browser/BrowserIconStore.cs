using System.Runtime.InteropServices.JavaScript;
using PalworldRandomizer.Serializer;

namespace PalworldRandomizer.Browser;

/// <summary>
/// Keeps each icon PNG file as one entry of the browser's IndexedDB through the module <c>icon-store.js</c>, under
/// the icon's name. <see cref="ImportAsync"/> imports the module before any other member is called.
/// </summary>
internal sealed partial class BrowserIconStore : IIconStore {
    /// <summary>
    /// The name the module is imported under.
    /// </summary>
    private const string ModuleName = "IconStore";

    /// <summary>
    /// The address of the module, relative to the .NET runtime's script in <c>_framework</c>.
    /// </summary>
    private const string ModuleUrl = "../icon-store.js";

    /// <summary>
    /// The character between two names in the text that <see cref="NamesAsync"/> returns.
    /// </summary>
    private const char NameSeparator = '\n';

    /// <summary>
    /// The character after which a data URL holds its base64 data.
    /// </summary>
    private const char DataUrlDataStart = ',';

    /// <summary>
    /// Guards <see cref="names"/>.
    /// </summary>
    private readonly Lock namesLock = new();

    /// <summary>
    /// The names the store holds, read from IndexedDB on the first <see cref="Exists"/> and kept up to date by
    /// <see cref="Write"/>. Null until then.
    /// </summary>
    private HashSet<string>? names;

    /// <summary>
    /// Imports the module <c>icon-store.js</c>.
    /// </summary>
    public static Task ImportAsync() => JSHost.ImportAsync(ModuleName, ModuleUrl);

    /// <inheritdoc/>
    public bool Exists(string name) {
        lock (namesLock) {
            names ??= [.. NamesAsync().GetAwaiter().GetResult().Split(NameSeparator,
                StringSplitOptions.RemoveEmptyEntries)];
            return names.Contains(name);
        }
    }

    /// <inheritdoc/>
    public void Write(string name, byte[] png) {
        PutAsync(name, new ArraySegment<byte>(png)).GetAwaiter().GetResult();

        lock (namesLock) {
            names?.Add(name);
        }
    }

    /// <inheritdoc/>
    public async Task<byte[]> ReadAsync(string name) {
        string dataUrl = await GetAsync(name)
            ?? throw new FileNotFoundException($"The icon store holds no icon '{name}'.", name);
        return Convert.FromBase64String(dataUrl[(dataUrl.IndexOf(DataUrlDataStart) + 1)..]);
    }

    /// <summary>
    /// Stores <paramref name="png"/> under <paramref name="name"/>. Completes once the IndexedDB transaction is
    /// complete.
    /// </summary>
    [JSImport("put", ModuleName)]
    private static partial Task PutAsync(string name, [JSMarshalAs<JSType.MemoryView>] ArraySegment<byte> png);

    /// <summary>
    /// The entry under <paramref name="name"/> as a data URL, or null when the store holds no entry of that name.
    /// </summary>
    [JSImport("get", ModuleName)]
    private static partial Task<string?> GetAsync(string name);

    /// <summary>
    /// The names of all entries, separated by <see cref="NameSeparator"/>.
    /// </summary>
    [JSImport("names", ModuleName)]
    private static partial Task<string> NamesAsync();
}