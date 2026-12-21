using Nito.AsyncEx;
using PalworldRandomizer.Presentation.Startup;
using PalworldRandomizer.Presentation.Storage;
using PalworldRandomizer.Presentation.Wire;

namespace PalworldRandomizer.Electron;

/// <summary>
/// The entry point of the app's .NET process in the Electron host, which the host's main process starts and talks to
/// through the standard input and output of this process.
/// </summary>
internal static class Program {
    /// <summary>
    /// Starts the app with its settings in files and its errors in <c>error-log.txt</c> on a thread of its own with a
    /// synchronization context, links it to the renderer of the host's window through an <see cref="ElectronChannel"/>,
    /// draws the window and carries the messages until the host closes the standard input.
    /// </summary>
    private static void Main() => AsyncContext.Run(() => {
        ElectronChannel channel = new(Console.OpenStandardInput(), Console.OpenStandardOutput());
        RendererLink link = new(new AppStart().Start(FolderSettingsStorage.InAppData(), new AppDataErrorLog()),
            channel.Apply);
        link.Draw();
        return channel.CarryAsync(link);
    });
}
