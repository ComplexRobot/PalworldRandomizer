using System.Runtime.Versioning;
using PalworldRandomizer.Presentation.Startup;
using PalworldRandomizer.Presentation.Wire;

[assembly: SupportedOSPlatform("browser")]

namespace PalworldRandomizer.Browser;

/// <summary>
/// The entry point of the browser app.
/// </summary>
internal static class Program {
    /// <summary>
    /// Imports the module of the <see cref="BrowserIconStore"/>, starts the app with its settings and its error log in
    /// the browser's storage, starts the renderer of the page, hands the app's link to it each report and error from
    /// then on and draws the window.
    /// </summary>
    private static async Task Main(string[] _) {
        await BrowserIconStore.ImportAsync();
        LocalStorage storage = new();
        RendererLink link = new(new AppStart().Start(storage, storage), HostScript.Apply);
        HostScript.Start();
        _ = HandOnAsync(HostScript.NextReportAsync, link.Receive);
        _ = HandOnAsync(HostScript.NextErrorAsync, link.ReportError);
        link.Draw();
    }

    /// <summary>
    /// Hands <paramref name="take"/> each text that <paramref name="next"/> gives, one after the other, while the page
    /// is open.
    /// </summary>
    private static async Task HandOnAsync(Func<Task<string>> next, Action<string> take) {
        while (true) {
            take(await next());
        }
    }
}