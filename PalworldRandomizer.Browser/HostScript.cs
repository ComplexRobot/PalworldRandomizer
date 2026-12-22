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
    /// Takes the text of the next error that the page met, in their order. The task ends once it met one.
    /// </summary>
    [JSImport("NextError", _moduleName)]
    public static partial Task<string> NextErrorAsync();
}