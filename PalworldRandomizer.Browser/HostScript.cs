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
    /// Starts the renderer of the page, which hands <paramref name="send"/> each report, <paramref name="ask"/> each
    /// query and <paramref name="fail"/> the text of each error that it met. The page's thread calls each of them and
    /// waits for it to return.
    /// </summary>
    [JSImport("Start", _moduleName)]
    public static partial void Start([JSMarshalAs<JSType.Function<JSType.String>>] Action<string> send,
        [JSMarshalAs<JSType.Function<JSType.String, JSType.String>>] Func<string, string> ask,
        [JSMarshalAs<JSType.Function<JSType.String>>] Action<string> fail);

    /// <summary>
    /// Hands the renderer the text of an update message, without waiting for it to apply it, so that the app may hand
    /// it one inside a call that the page's thread waits for.
    /// </summary>
    public static void Apply(string message) => _ = ApplyAsync(message);

    /// <summary>
    /// Hands the renderer the text of an update message. The task ends once the renderer applied it.
    /// </summary>
    [JSImport("Apply", _moduleName)]
    private static partial Task ApplyAsync(string message);
}