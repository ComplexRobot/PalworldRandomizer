using Nito.AsyncEx;
using PalworldRandomizer.Presentation.Startup;
using PalworldRandomizer.Presentation.Storage;
using PalworldRandomizer.Presentation.Wire;

namespace PalworldRandomizer.AppProcess;

/// <summary>
/// The entry point of the app's process, which the page of the desktop host PalworldRandomizer.Tauri starts and talks
/// to through the standard input and output of this process.
/// </summary>
internal static class Program {
    /// <summary>
    /// Starts the app with its settings in files and its errors in <c>error-log.txt</c> on a thread with a
    /// synchronization context, draws its window through the page and takes the frames of the page until the host is
    /// gone, on another thread, so that the page never waits for the work of the app.
    /// </summary>
    private static void Main() => AsyncContext.Run(static () => {
        HostChannel channel = new(Console.OpenStandardInput(), Console.OpenStandardOutput());
        StartedApp started = new AppStart().Start(FolderSettingsStorage.InAppData(), new AppDataErrorLog(), channel);
        RendererLink link = new(started, channel.Update);
        link.Draw();
        return Task.Run(() => channel.TakeFrames(link));
    });
}