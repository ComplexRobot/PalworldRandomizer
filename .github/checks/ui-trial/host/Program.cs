using System.Net.Mime;
using PalworldRandomizer.WebWindow;
using Photino.NET;

namespace TrialWindow;

/// <summary>
/// The window of the UI trial: made as the app makes its own, on a page whose files lie in a folder.
/// </summary>
internal static class Program {
    /// <summary>
    /// Opens the page that TRIAL_PAGE names in the folder TRIAL_FOLDER through the custom scheme of the app, and adds
    /// each message of the page as a line to the file TRIAL_REPORT.
    /// </summary>
    [STAThread]
    public static void Main() {
        string folder = Variable("TRIAL_FOLDER");
        using StreamWriter report = new(Variable("TRIAL_REPORT")) { AutoFlush = true, NewLine = "\n" };
        PhotinoWindow window = FramelessWindow.Make("Trial", static () =>
            Path.Join(Path.GetTempPath(), "ui-trial-web-view"));
        _ = window.RegisterWebMessageReceivedHandler((_, message) => report.WriteLine(message));
        PageScheme.Serve(window, Variable("TRIAL_PAGE"), address => Open(folder, address));
        window.WaitForClose();
    }

    /// <summary>
    /// The value of the environment variable.
    /// </summary>
    private static string Variable(string name) => Environment.GetEnvironmentVariable(name)
        ?? throw new InvalidOperationException($"{name} is not set.");

    /// <summary>
    /// The file in the folder that the address names.
    /// </summary>
    private static PageFile Open(string folder, Uri address) {
        string path = Path.Join(folder, address.AbsolutePath.TrimStart('/'));
        string type = Path.GetExtension(path) switch {
            ".html" => MediaTypeNames.Text.Html,
            ".js" => MediaTypeNames.Text.JavaScript,
            ".css" => MediaTypeNames.Text.Css,
            ".woff2" => MediaTypeNames.Font.Woff2,
            _ => MediaTypeNames.Text.Plain,
        };
        return new(File.Exists(path) ? new MemoryStream(File.ReadAllBytes(path)) : Stream.Null, type);
    }
}
