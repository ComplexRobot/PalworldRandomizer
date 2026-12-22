using System.Runtime.InteropServices.JavaScript;

namespace PalworldRandomizer.Browser;

/// <summary>
/// The calls of the page's script host.js, which it gives the app under the module name <see cref="_moduleName"/>.
/// </summary>
internal static partial class HostScript {
    /// <summary>
    /// The name of the module under which host.js gives the app its calls.
    /// </summary>
    private const string _moduleName = "host";

    /// <summary>
    /// Starts the renderer of the page, whose reports and errors the page keeps until the app takes them.
    /// </summary>
    [JSImport("Start", _moduleName)]
    public static partial void Start();

    /// <summary>
    /// Takes the text of the next report message of the renderer, in the order in which it sent them. The task ends
    /// once the renderer sent one, and the page's thread never waits for the app.
    /// </summary>
    [JSImport("NextReport", _moduleName)]
    public static partial Task<string> NextReportAsync();

    /// <summary>
    /// Takes the text of the next error that the renderer met, in their order. The task ends once it met one.
    /// </summary>
    [JSImport("NextError", _moduleName)]
    public static partial Task<string> NextErrorAsync();

    /// <summary>
    /// Hands the renderer the text of an update message, without waiting for it to apply it.
    /// </summary>
    public static void Apply(string message) => _ = ApplyAsync(message);

    /// <summary>
    /// Hands the renderer the text of an update message. The task ends once the renderer applied it.
    /// </summary>
    [JSImport("Apply", _moduleName)]
    private static partial Task ApplyAsync(string message);
}