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
    /// the browser's storage, starts the renderer of the page, draws the window and hands the app's link to the
    /// renderer each report and error while the page is open. Ends only with the first error of handing them on.
    /// </summary>
    private static async Task Main(string[] _) {
        await BrowserIconStore.ImportAsync();
        LocalStorage storage = new();
        RendererLink link = new(new AppStart().Start(storage, storage), HostScript.Apply);
        HostScript.Start();
        link.Draw();
        await await Task.WhenAny(HandOnAsync(HostScript.NextReportAsync, link.Receive),
            HandOnAsync(HostScript.NextErrorAsync, link.ReportError));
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