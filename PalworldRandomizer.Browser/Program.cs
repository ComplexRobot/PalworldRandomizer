using System.Runtime.Versioning;
using PalworldRandomizer.Presentation.Storage;

[assembly: SupportedOSPlatform("browser")]

namespace PalworldRandomizer.Browser;

/// <summary>
/// The entry point of the browser app.
/// </summary>
internal static class Program {
    /// <summary>
    /// Logs each error of the page in the browser's storage while the page is open. Ends only with the first error of
    /// doing so.
    /// </summary>
    private static async Task Main(string[] _) {
        IErrorLog errors = new LocalStorage();

        while (true) {
            errors.AppendPageError(await HostScript.NextErrorAsync());
        }
    }
}