using System.Runtime.InteropServices;
using PalworldRandomizer.Presentation.Storage;

namespace PalworldRandomizer.AppProcess;

/// <summary>
/// The entry point of the app's process, which the page of the desktop host PalworldRandomizer.Tauri starts. The host
/// adds what this process writes to the standard error to the error log once the process ended by itself.
/// </summary>
internal static class Program {
    /// <summary>
    /// Holds the .NET that the app installed, if the process runs on one, and writes one line to the standard output,
    /// which tells the host that .NET runs the program. Then removes the .NET of older patches and runs until the host
    /// closes the standard input, which it also does when it is killed.
    /// </summary>
    private static async Task Main() {
        using var dotNet = InstalledDotNet.Hold(RuntimeEnvironment.GetRuntimeDirectory());
        Console.OpenStandardOutput().Write("Ready\n"u8);
        await Task.WhenAll(Task.Run(() => dotNet?.RemoveOlder()),
            Console.OpenStandardInput().CopyToAsync(Stream.Null));
    }
}