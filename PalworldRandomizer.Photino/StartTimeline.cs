using System.Diagnostics;
using System.Globalization;

namespace PalworldRandomizer.Photino;

/// <summary>
/// Diagnostic only: prints each step of the start with the milliseconds since the process started, to standard output
/// and to the file that the environment variable PHOTINO_TIMELINE names, or photino-timeline.txt in the temporary folder.
/// </summary>
internal sealed class StartTimeline {
    /// <summary>
    /// The milliseconds since 1970 at which the process started.
    /// </summary>
    private readonly double _processStart =
        new DateTimeOffset(Process.GetCurrentProcess().StartTime).ToUnixTimeMilliseconds();

    /// <summary>
    /// The file that takes each line.
    /// </summary>
    private readonly string _file = Environment.GetEnvironmentVariable("PHOTINO_TIMELINE")
        ?? Path.Combine(Path.GetTempPath(), "photino-timeline.txt");

    /// <summary>
    /// The lock around each write.
    /// </summary>
    private readonly Lock _lock = new();

    /// <summary>
    /// Prints the step of the host at the current time.
    /// </summary>
    public void Mark(string step) => Write(DateTimeOffset.UtcNow.ToUnixTimeMilliseconds(), "host", step);

    /// <summary>
    /// Prints the step of the page in <paramref name="text"/>, which starts with the milliseconds since 1970.
    /// </summary>
    public void PageMark(string text) {
        string[] parts = text.Split(' ', 2);
        Write(double.Parse(parts[0], CultureInfo.InvariantCulture), "page", parts.ElementAtOrDefault(1) ?? "");
    }

    /// <summary>
    /// Writes the line of the step at <paramref name="time"/>.
    /// </summary>
    private void Write(double time, string source, string step) {
        string line = string.Create(CultureInfo.InvariantCulture,
            $"{time - _processStart,8:F0} ms {source} [thread {Environment.CurrentManagedThreadId}] {step}"
            + $" (process start {_processStart:F0})");

        lock (_lock) {
            Console.Out.WriteLine(line);
            Console.Out.Flush();
            File.AppendAllText(_file, line + "\n");
        }
    }
}
