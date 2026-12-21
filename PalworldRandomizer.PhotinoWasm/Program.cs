namespace PalworldRandomizer.PhotinoWasm;

/// <summary>
/// The entry point of the desktop app on Photino, whose page runs the browser app in WebAssembly.
/// </summary>
internal static class Program {
    /// <summary>
    /// Serves the browser app's page on the loopback address, shows it in the app window until the window closes and
    /// then stops serving it. Photino needs the thread of <see cref="Main"/> to be the system's UI thread, a
    /// single-threaded apartment on Windows.
    /// </summary>
    [STAThread]
    private static void Main() {
        Environment.Exit(3);
        using var server = PageServer.Start();
        new AppWindow(server.PageAddress, new WindowMessages()).ShowUntilClosed();
    }
}