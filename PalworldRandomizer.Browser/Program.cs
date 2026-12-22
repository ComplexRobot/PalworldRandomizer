using System.Runtime.Versioning;
using PalworldRandomizer.Presentation.Storage;

[assembly: SupportedOSPlatform("browser")]

namespace PalworldRandomizer.Browser;

/// <summary>
/// The entry point of the browser app.
/// </summary>
internal static class Program {
    /// <summary>
    /// Imports the module of the <see cref="BrowserIconStore"/> and logs each error of the page in the browser's
    /// storage while the page is open. Ends only with the first error of doing so.
    /// </summary>
    private static async Task Main(string[] _) {
        await BrowserIconStore.ImportAsync();
        IErrorLog errors = new LocalStorage();

        while (true) {
            errors.AppendPageError(await HostScript.NextErrorAsync());
        }
    }
}