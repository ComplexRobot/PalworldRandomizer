using System.Text.Json;

namespace PalworldRandomizer.Desktop;

/// <summary>
/// The entry point of the app's process, which the page of the desktop host starts. The host adds what this process
/// writes to the standard error to the error log once the process ended by itself. When a developer starts the process
/// instead, it opens the host first, so that the debugger is attached to the process that does the work.
/// </summary>
internal static class Program {
    /// <summary>
    /// The environment variable in which the page names each .NET that the app installed, as the JSON text of an
    /// <see cref="InstalledDotNets"/>.
    /// </summary>
    private const string _installedDotNets = "PALWORLD_RANDOMIZER_DOTNET";

    /// <summary>
    /// Works for the page, or passes on what the page and the process that opened its host send each other. Opens the
    /// host when no page started the process. The host ends the process that its page started when it closes, and when
    /// the host is killed, the standard input ends. The process then ends at once, whatever its other threads do: this
    /// thread alone waits for that end, and Exit waits for no other one.
    /// </summary>
    private static void Main() {
        if (Environment.GetEnvironmentVariable(_installedDotNets) is not string installed) {
            HostPipe.OpenHost(Work);
        } else if (!HostPipe.PassOn(installed)) {
            Work(installed, Console.OpenStandardInput(), Console.OpenStandardOutput());
        }

        Environment.Exit(0);
    }

    /// <summary>
    /// Holds its own file and the .NET that the app installed, if the page's process runs on one, and writes one line
    /// to <paramref name="toPage"/>, which tells the host that .NET runs the program. Then removes each .NET and each
    /// program that the app no longer needs, and writes a line for each that stays, which the host adds to the error
    /// log. Returns once <paramref name="fromPage"/> ends.
    /// </summary>
    private static void Work(string installedText, Stream fromPage, Stream toPage) {
        InstalledDotNets installed = ReadInstalled(installedText);

        using (Environment.ProcessPath is string program ? File.OpenRead(program) : null)
        using (installed.Hold()) {
            using StreamWriter output = new(toPage) { AutoFlush = true };
            output.WriteLine("Ready");
            _ = Task.Run(() => installed.RemoveUnneeded(output));
            fromPage.CopyTo(Stream.Null);
        }
    }

    /// <summary>
    /// What the page tells about each .NET that the app installed. Throws when the page left a part out.
    /// </summary>
    private static InstalledDotNets ReadInstalled(string text) => JsonSerializer.Deserialize<InstalledDotNets>(text)
        ?? throw new JsonException($"The variable {_installedDotNets} names no .NET.");
}