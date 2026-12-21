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
    /// the browser's storage, starts the renderer of the page with the app's link to it and draws the window.
    /// </summary>
    private static async Task Main(string[] _) {
        await BrowserIconStore.ImportAsync();
        LocalStorage storage = new();
        RendererLink link = new(new AppStart().Start(storage, storage), HostScript.Apply);
        HostScript.Start(link.Receive, link.Answer, link.ReportError);
        link.Draw();
    }
}