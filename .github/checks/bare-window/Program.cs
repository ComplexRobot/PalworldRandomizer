using PalworldRandomizer.WebWindow;
using Photino.NET;

namespace BareWindow;

/// <summary>
/// The entry point of the bare window, the least that a desktop app on Photino can start: a window made as the app
/// makes its own, on an empty page that comes through the same custom scheme. desktop_speed.py compares the app's start
/// with it.
/// </summary>
internal static class Program {
    /// <summary>
    /// The title of the window.
    /// </summary>
    private const string _title = "Bare window";

    /// <summary>
    /// The path in the user's folder for app data, where the app's own lies too, of the folder that holds the folders
    /// of the web view on Windows.
    /// </summary>
    private const string _webViewFolder = @"PalworldRandomizerBareWindow\WebView";

    /// <summary>
    /// The environment variable that names another page of the resources, for the trial's scroll measurement.
    /// </summary>
    private const string _pageVariable = "TRIAL_PAGE";

    /// <summary>
    /// The address of the page, relative to its folder.
    /// </summary>
    private const string _pageAddress = "index.html";

    /// <summary>
    /// The start of each message of the page, whose rest is a phase of the start.
    /// </summary>
    private const string _phaseTag = "Phase:";

    /// <summary>
    /// Opens the window on the page, writes each phase of the start and runs the window until it closes.
    /// </summary>
    [STAThread]
    public static void Main() {
        StartLog.End(StartPhase.MainStarted);
        PhotinoWindow window = FramelessWindow.Make(_title,
            static () => Path.Join(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                _webViewFolder));
        window.WindowCreated += static (_, _) => StartLog.End(StartPhase.WindowOpened);
        _ = window.RegisterWebMessageReceivedHandler(
            static (_, message) => StartLog.Write(message[_phaseTag.Length..]));
        PageScheme.Serve(window, Environment.GetEnvironmentVariable(_pageVariable) ?? _pageAddress,
            new PageFiles(typeof(Program).Assembly).Open);
        window.WaitForClose();
    }
}