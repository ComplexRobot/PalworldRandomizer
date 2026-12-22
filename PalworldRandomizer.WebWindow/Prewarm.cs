using System.Runtime.InteropServices;
using System.Runtime.InteropServices.Marshalling;

namespace PalworldRandomizer.WebWindow;

[GeneratedComInterface(StringMarshalling = StringMarshalling.Utf16)]
[Guid("2fde08a8-1e9a-4766-8c05-95a9ceb9d1c5")]
internal partial interface IOptions {
    [PreserveSig] int GetArguments(out nint value);
    [PreserveSig] int PutArguments(string value);
    [PreserveSig] int GetLanguage(out nint value);
    [PreserveSig] int PutLanguage(string value);
    [PreserveSig] int GetVersion(out nint value);
    [PreserveSig] int PutVersion(string value);
    [PreserveSig] int GetSignOn(out int value);
    [PreserveSig] int PutSignOn(int value);
}

[GeneratedComInterface]
[Guid("4e8a3389-c9d8-4bd2-b6b5-124fee6cc14d")]
internal partial interface IEnvironmentHandler {
    [PreserveSig] int Invoke(int result, nint environment);
}

[GeneratedComInterface]
[Guid("6c4819f3-c9b7-4260-8127-c9f5bde7f68c")]
internal partial interface IControllerHandler {
    [PreserveSig] int Invoke(int result, nint controller);
}

[GeneratedComClass]
internal sealed partial class Options : IOptions {
    public int GetArguments(out nint value) {
        value = Marshal.StringToCoTaskMemUni("--user-agent=\"Photino WebView\" --autoplay-policy=no-user-gesture-required --allow-file-access-from-files --enable-javascript-clipboard-access --enable-usermedia-screen-capturing ");
        return 0;
    }
    public int PutArguments(string value) => 0;
    public int GetLanguage(out nint value) { value = 0; return 0; }
    public int PutLanguage(string value) => 0;
    public int GetVersion(out nint value) { value = Marshal.StringToCoTaskMemUni("104.0.1293.44"); return 0; }
    public int PutVersion(string value) => 0;
    public int GetSignOn(out int value) { value = 0; return 0; }
    public int PutSignOn(int value) => 0;
}

[GeneratedComClass]
internal sealed unsafe partial class Prewarm : IEnvironmentHandler, IControllerHandler {
    private static readonly StrategyBasedComWrappers _wrappers = new();
    private static readonly Prewarm _instance = new();

    [LibraryImport("WebView2Loader", StringMarshalling = StringMarshalling.Utf16)]
    private static partial int CreateCoreWebView2EnvironmentWithOptions(string? runtime, string folder, IOptions options, IEnvironmentHandler handler);

    [LibraryImport("ole32")]
    private static partial int CoInitializeEx(nint reserved, int kind);

    [LibraryImport("user32")]
    private static partial int GetMessageW(byte* message, nint window, uint first, uint last);

    [LibraryImport("user32")]
    private static partial nint DispatchMessageW(byte* message);

    public static void Start(string folder) {
        Thread thread = new(() => {
            _ = CoInitializeEx(0, 2);
            StartLog.Write($"PrewarmStarted {DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()}");
            int result = CreateCoreWebView2EnvironmentWithOptions(null, folder, new Options(), _instance);
            StartLog.Write($"PrewarmResult{result:x} {DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()}");
            byte* message = stackalloc byte[64];

            while (GetMessageW(message, 0, 0, 0) > 0) {
                _ = DispatchMessageW(message);
            }
        });
        thread.IsBackground = true;
        thread.SetApartmentState(ApartmentState.STA);
        thread.Start();
    }

    int IEnvironmentHandler.Invoke(int result, nint environment) {
        StartLog.Write($"PrewarmEnvironment{result:x} {DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()}");

        if (result != 0) {
            return 0;
        }

        nint unknown = _wrappers.GetOrCreateComInterfaceForObject(_instance, CreateComInterfaceFlags.None);
        Guid id = new("6c4819f3-c9b7-4260-8127-c9f5bde7f68c");
        _ = Marshal.QueryInterface(unknown, in id, out nint handler);
        int created = ((delegate* unmanaged<nint, nint, nint, int>)(*(nint**)environment)[3])(environment, -3, handler);
        StartLog.Write($"PrewarmAsked{created:x} {DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()}");
        return 0;
    }

    int IControllerHandler.Invoke(int result, nint controller) {
        StartLog.Write($"PrewarmController{result:x} {DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()}");

        if (result == 0) {
            _ = Marshal.AddRef(controller);
        }

        return 0;
    }
}
