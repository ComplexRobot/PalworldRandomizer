namespace PalworldRandomizer.Linux;

/// <summary>
/// The hand-over to GLib's main loop, the thread that GTK runs on, of work from another thread.
/// </summary>
internal static class MainLoop {
    /// <summary>
    /// Queues <paramref name="action"/> to run once on GLib's main loop, at GLib's default priority. Any thread may
    /// call it.
    /// </summary>
    public static void Post(Action action) => GLib.Functions.IdleAdd(GLib.Constants.PRIORITY_DEFAULT, () => {
        action();
        return false;
    });
}