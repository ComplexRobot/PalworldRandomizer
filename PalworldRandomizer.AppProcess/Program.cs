using System.Runtime.InteropServices;
using System.Text.Json;
using PalworldRandomizer.Presentation.Storage;

namespace PalworldRandomizer.AppProcess;

/// <summary>
/// The entry point of the app's process, which the page of the desktop host PalworldRandomizer.Tauri starts and writes
/// to through the standard input of this process.
/// </summary>
internal static class Program {
    /// <summary>
    /// Holds the .NET that the app installed, if the process runs on one, and writes one line to the standard output,
    /// which tells the host that .NET runs the program. Then removes the .NET of older patches and appends each error
    /// of the page to <c>error-log.txt</c> until the host closes the standard input, which it also does when it is
    /// killed. Each line of the input is the text of one error as a JSON string.
    /// </summary>
    private static async Task Main() {
        using InstalledDotNet? dotNet = InstalledDotNet.Hold(RuntimeEnvironment.GetRuntimeDirectory());
        Console.OpenStandardOutput().Write("Ready\n"u8);
        AppDataErrorLog errors = new();
        await Task.WhenAll(Task.Run(() => dotNet?.RemoveOlder()), LogErrors(Console.OpenStandardInput(), errors));
    }

    /// <summary>
    /// Appends the error in each line of <paramref name="input"/> to <paramref name="errors"/> until the input ends.
    /// Throws when a line is not a JSON string.
    /// </summary>
    private static async Task LogErrors(Stream input, IErrorLog errors) {
        using StreamReader reader = new(input);

        while (await reader.ReadLineAsync() is string line) {
            errors.AppendPageError(JsonSerializer.Deserialize<string>(line)
                ?? throw new JsonException("The page sent no text for an error."));
        }
    }
}