using System.Runtime.InteropServices.JavaScript;
using PalworldRandomizer.Presentation.Storage;

namespace PalworldRandomizer.Browser;

/// <summary>
/// Keeps each icon PNG file as one entry of the browser's IndexedDB through the module <c>icon-store.js</c>, under
/// the icon's name. <see cref="ImportAsync"/> imports the module before any other member is called.
/// </summary>
internal sealed partial class BrowserIconStore : IIconStore {
    /// <summary>
    /// The name the module is imported under.
    /// </summary>
    private const string _moduleName = "IconStore";

    /// <summary>
    /// The address of the module, relative to the .NET runtime's script in <c>_framework</c>.
    /// </summary>
    private const string _moduleUrl = "../icon-store.js";

    /// <summary>
    /// The character between two names in the text that <see cref="NamesAsync"/> returns.
    /// </summary>
    private const char _nameSeparator = '\n';

    /// <summary>
    /// The character after which a data URL holds its base64 data.
    /// </summary>
    private const char _dataUrlDataStart = ',';

    /// <summary>
    /// The names the store holds, read from IndexedDB on the first <see cref="Exists"/>.
    /// </summary>
    private readonly KnownIconNames _names = new(ReadNames);

    /// <summary>
    /// Imports the module <c>icon-store.js</c>.
    /// </summary>
    public static Task ImportAsync() => JSHost.ImportAsync(_moduleName, _moduleUrl);

    /// <inheritdoc/>
    public bool Exists(string name) => _names.Contains(name);

    /// <inheritdoc/>
    public void Write(string name, byte[] png) {
        PutAsync(name, new ArraySegment<byte>(png)).GetAwaiter().GetResult();
        _names.Add(name);
    }

    /// <inheritdoc/>
    public async Task<byte[]> ReadAsync(string name) {
        string dataUrl = await GetAsync(name)
            ?? throw new FileNotFoundException($"The icon store holds no icon '{name}'.", name);
        return Convert.FromBase64String(dataUrl[(dataUrl.IndexOf(_dataUrlDataStart) + 1)..]);
    }

    /// <summary>
    /// The names of all entries. Blocks until IndexedDB answers.
    /// </summary>
    private static string[] ReadNames() =>
        NamesAsync().GetAwaiter().GetResult().Split(_nameSeparator, StringSplitOptions.RemoveEmptyEntries);

    /// <summary>
    /// Stores <paramref name="png"/> under <paramref name="name"/>. Completes once the IndexedDB transaction is
    /// complete.
    /// </summary>
    [JSImport("Put", _moduleName)]
    private static partial Task PutAsync(string name, [JSMarshalAs<JSType.MemoryView>] ArraySegment<byte> png);

    /// <summary>
    /// The entry under <paramref name="name"/> as a data URL, or null when the store holds no entry of that name.
    /// </summary>
    [JSImport("Get", _moduleName)]
    private static partial Task<string?> GetAsync(string name);

    /// <summary>
    /// The names of all entries, separated by <see cref="_nameSeparator"/>.
    /// </summary>
    [JSImport("Names", _moduleName)]
    private static partial Task<string> NamesAsync();
}