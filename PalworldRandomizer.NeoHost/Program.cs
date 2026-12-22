using System.Globalization;
using System.Net;
using System.Net.Sockets;
using System.Runtime.InteropServices;
using NeoAstra;
using PalworldRandomizer.NeoHost.Splash;
using PalworldRandomizer.Photino;
using PalworldRandomizer.Presentation.Storage;
using PalworldRandomizer.WebWindow;

namespace PalworldRandomizer.NeoHost;

/// <summary>
/// The entry point of the desktop app on NeoAstra.
/// </summary>
internal static partial class Program {
    /// <summary>
    /// The title of the window.
    /// </summary>
    private const string _title = "Palworld Randomizer";

    /// <summary>
    /// The name of the folder in the app data folder that holds the folders of the web view on Windows.
    /// </summary>
    private const string _webViewFolder = "NeoWebView";

    /// <summary>
    /// The file in the folder of a web view on Windows that exists while a browser process of WebView2 uses the folder.
    /// </summary>
    private const string _browserLock = @"EBWebView\lockfile";

    /// <summary>
    /// The variable that keeps WebKitGTK from starting its web process in a sandbox of user namespaces.
    /// </summary>
    private const string _sandboxVariable = "WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS";

    /// <summary>
    /// The address of the page up to the side of the window buttons.
    /// </summary>
    private const string _pageAddress = "app://localhost/index.html?buttons=";

    /// <summary>
    /// The color that the page has at first.
    /// </summary>
    private static readonly NeoColor _background = new(18, 18, 18);

    /// <summary>
    /// Gives the page the calls of window.external that its host script expects.
    /// </summary>
    private const string _bridge = """
        (() => {
            const web = globalThis.chrome?.webview;
            const handler = globalThis.webkit?.messageHandlers?._neoastra_transport_v1;
            const external = {
                sendMessage: web ? message => web.postMessage(message)
                    : handler ? message => handler.postMessage(message)
                    : message => dispatchEvent(new CustomEvent("neoastra-transport-v1-post",
                        { detail: JSON.stringify(message) })),
                receiveMessage(callback) {
                    if (web) {
                        web.addEventListener("message", event => callback(event.data));
                    } else {
                        addEventListener("neoastramessage", event => callback(event.detail));
                    }
                },
            };
            Object.defineProperty(globalThis, "external", { value: external });
        })();
        """;

    /// <summary>
    /// Gives the page each press that WebKitGTK tells it as a move. The window manager takes the release that ends a
    /// drag of the window, so WebKitGTK takes the next press for that of a second button.
    /// </summary>
    private const string _lostPresses = """
        (() => {
            let isTold = false;
            addEventListener("pointerdown", () => isTold = true, true);
            addEventListener("mousedown", event => {
                if (!isTold && event.button === 0) {
                    // The last drag still captures the pointer, so event.target is what it dragged.
                    const pressed = document.elementFromPoint(event.clientX, event.clientY) ?? event.target;
                    pressed.dispatchEvent(new PointerEvent("pointerdown", {
                        bubbles: true, cancelable: true, composed: true, pointerId: 1, pointerType: "mouse",
                        isPrimary: true, button: 0, buttons: 1, clientX: event.clientX, clientY: event.clientY,
                        screenX: event.screenX, screenY: event.screenY,
                    }));
                }

                isTold = false;
            }, true);
        })();
        """;

    /// <summary>
    /// The open port that a planted fault asks for.
    /// </summary>
    private static TcpListener? _planted;

    /// <summary>
    /// Whether the environment plants the fault for a check of the trial.
    /// </summary>
    public static bool HasFault(string name) => Environment.GetEnvironmentVariable("TRIAL_FAULT") == name;

    /// <summary>
    /// Writes the phase as ended now.
    /// </summary>
    public static void EndPhase(string phase) =>
        StartLog.Write($"{phase} {DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()}");

    /// <summary>
    /// Runs the window until it closes.
    /// </summary>
    [STAThread]
    public static int Main() {
        StartLog.End(StartPhase.MainStarted);

        if (OperatingSystem.IsLinux() && Environment.GetEnvironmentVariable("TRIAL_SANDBOX") is null) {
            _ = SetVariable(_sandboxVariable, "1", 1);
        }

        if (HasFault("open-port")) {
            _planted = new(IPAddress.Loopback, 0);
            _planted.Start();
        }

        RunningApp? app = null;
        int code = NeoApplication.Run(new() { ApplicationName = _title },
            async application => await Open(application, made => app = made));
        app?.Dispose();
        return code;
    }

    /// <summary>
    /// Opens the window with the splash, starts the app and opens the page behind the splash.
    /// </summary>
    private static async Task Open(NeoApplication application, Action<RunningApp> keep) {
        NeoWindow window = application.CreateWindow(new() {
            Title = _title,
            Width = 1000,
            Height = 700,
            MinimumClientSize = new(480, 360),
            StartupLocation = NeoWindowStartupLocation.Center,
            BackgroundColor = _background,
            HasDecorations = !OperatingSystem.IsLinux() && !HasFault("no-snap"),
            TitleBar = new(TitleBarStyle()) { Height = 32 },
        });
        ISplash splash = OperatingSystem.IsWindows() ? new WindowsSplash()
            : OperatingSystem.IsMacOS() ? new MacSplash() : new LinuxSplash();

        if (!HasFault("no-splash")) {
            splash.Draw(window);
        }

        window.Show();
        window.Activate();
        StartLog.End(StartPhase.WindowOpened);

        if (!HasFault("no-splash")) {
            await splash.WaitUntilShown();
            EndPhase("SplashDrawn");
        }

        WindowFrame frame = new(window, application.Dispatcher);
        PageSender sender = new(application.Dispatcher);
        RunningApp app = new(sender, frame);
        keep(app);

        NeoEnvironment environment = await application.CreateEnvironmentAsync(new() {
            UserDataRoot = OperatingSystem.IsWindows()
                ? FreeFolder(FolderSettingsStorage.AppDataFolder(_webViewFolder)) : null,
            BrowserRuntimePath = Environment.GetEnvironmentVariable("TRIAL_RUNTIME"),
            CustomSchemes = [NeoCustomScheme.Application("app", new PageProvider(new(typeof(Program).Assembly)))],
        });
        EndPhase("EnvironmentOpened");
        NeoAstra.NeoAstra view = await environment.CreateWebViewAsync(splash.Host(window), new() {
            ViewLabel = "page",
            BridgePolicy = NeoBridgePolicy.TrustEntireView,
            BrowserFeatures = BrowserFeatures(),
        });
        splash.Raise();
        EndPhase("WebViewOpened");
        sender.View = view;

        if (OperatingSystem.IsLinux()) {
            LinuxWindow.TurnOffDebugger(window.GetNativeHandle(NeoNativeHandleKind.GtkWindow).Value);
        }

        HostChannel channel = new(frame, sender, app, () => {
            splash.Remove();
            view.Focus();
            EndPhase("Revealed");
        });
        view.MessageReceived += (_, message) => {
            splash.ShowView();
            channel.Receive(message.Json);
        };

        if (OperatingSystem.IsWindows() && TitleBarStyle() == NeoWindowTitleBarStyle.Hidden
            && !HasFault("no-snap-layouts")) {
            SnapButton.Open(window, () => frame.IsMaximized = !frame.IsMaximized);
        }

        view.ProcessFailed += (_, failure) => {
            if (!HasFault("silent-ends")) {
                Console.WriteLine($"Ended web view process: {failure.Kind}, crash {failure.IsCrash}, "
                    + $"{failure.RecoveryAction}, code {failure.NativeCode}, {failure.ProcessDescription}");
            }
        };
        view.NavigationCompleted += (_, _) => splash.ShowView();
        _ = await view.AddScriptAsync(_bridge, new() { MainFrameOnly = !OperatingSystem.IsWindows() });

        if (OperatingSystem.IsLinux() && !HasFault("lost-release")) {
            _ = await view.AddScriptAsync(_lostPresses, new() { MainFrameOnly = true });
        }

        WindowButtonSide side = OperatingSystem.IsMacOS() ? WindowButtonSide.Left : WindowButtonSide.Right;
        await view.NavigateAsync(new(PageAddress(side)));
    }

    /// <summary>
    /// The address of the page with its window buttons at <paramref name="side"/>, or of the page of the trial that the
    /// environment names.
    /// </summary>
    private static string PageAddress(WindowButtonSide side) =>
        Environment.GetEnvironmentVariable("TRIAL_PAGE") is string page ? $"app://localhost/{page}"
        : $"{_pageAddress}{side}";

    /// <summary>
    /// What the web view does itself: nothing that a browser does with its keys, its menus and its tools.
    /// </summary>
    private static NeoBrowserFeatures BrowserFeatures() {
        if (HasFault("browser-keys")) {
            return new();
        }

        var features = NeoBrowserFeatures.ApplicationShell();
        features.DevTools = false;
        return features;
    }

    /// <summary>
    /// The style of the title bar: the page's own buttons, or on demand those that NeoAstra draws over the page.
    /// </summary>
    private static NeoWindowTitleBarStyle TitleBarStyle() => OperatingSystem.IsLinux() ? NeoWindowTitleBarStyle.Default
        : Environment.GetEnvironmentVariable("TRIAL_BUTTONS") == "system" ? NeoWindowTitleBarStyle.Overlay
        : NeoWindowTitleBarStyle.Hidden;

    /// <summary>
    /// The first numbered folder in <paramref name="folders"/> that no browser process of WebView2 uses.
    /// </summary>
    private static string FreeFolder(string folders) => Enumerable.Range(1, int.MaxValue)
        .Select(number => Path.Join(folders, number.ToString(CultureInfo.InvariantCulture)))
        .First(static folder => !File.Exists(Path.Join(folder, _browserLock)));

    /// <summary>
    /// Sets the environment variable of this process where its native libraries read it. Returns 0, or -1 when it
    /// failed.
    /// </summary>
    [LibraryImport("libc", EntryPoint = "setenv", StringMarshalling = StringMarshalling.Utf8)]
    private static partial int SetVariable(string name, string value, int overwrite);
}
