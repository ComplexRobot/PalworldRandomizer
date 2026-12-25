using System.Text.Json;

namespace PalworldRandomizer.AppProcess;

/// <summary>
/// The entry point of the app's process, which the page of the desktop host PalworldRandomizer.Tauri starts. The host
/// adds what this process writes to the standard error to the error log once the process ended by itself.
/// </summary>
internal static class Program {
    /// <summary>
    /// The environment variable in which the page names each .NET that the app installed, as the JSON text of an
    /// <see cref="InstalledDotNets"/>.
    /// </summary>
    private const string _installedDotNets = "PALWORLD_RANDOMIZER_DOTNET";

    /// <summary>
    /// Holds its own file and the .NET that the app installed, if the process runs on one, and writes one line to the
    /// standard output, which tells the host that .NET runs the program. Then removes each .NET and each program that
    /// the app no longer needs, and writes a line for each that stays, which the host adds to the error log. The host
    /// ends this process when it closes, and when the host is killed, the standard input ends. The process then ends at
    /// once, whatever its other threads do: this thread alone waits for that end, and Exit waits for no other one.
    /// </summary>
    private static void Main() {
        InstalledDotNets installed = ReadInstalled();

        using (Environment.ProcessPath is string program ? File.OpenRead(program) : null)
        using (installed.Hold()) {
            using StreamWriter output = new(Console.OpenStandardOutput()) { AutoFlush = true };
            output.WriteLine("Ready");
            _ = Task.Run(() => installed.RemoveUnneeded(output));
            Console.OpenStandardInput().CopyTo(Stream.Null);
            Environment.Exit(0);
        }
    }

    /// <summary>
    /// What the page tells about each .NET that the app installed. Throws when the page told nothing or left a part
    /// out.
    /// </summary>
    private static InstalledDotNets ReadInstalled() {
        string text = Environment.GetEnvironmentVariable(_installedDotNets)
            ?? throw new InvalidOperationException($"The variable {_installedDotNets} is missing.");
        return JsonSerializer.Deserialize<InstalledDotNets>(text)
            ?? throw new JsonException($"The variable {_installedDotNets} names no .NET.");
    }
}