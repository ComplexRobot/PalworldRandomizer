namespace PalworldRandomizer.WebWindow;

/// <summary>
/// Writes each phase of the start to standard output as one line: <c>Phase</c>, the name of the phase and the time at
/// which it ended, in milliseconds since 1970.
/// </summary>
public static class StartLog {
    /// <summary>
    /// Writes <paramref name="phase"/> as ended now.
    /// </summary>
    public static void End(StartPhase phase) =>
        Write($"{phase} {TimeProvider.System.GetUtcNow().ToUnixTimeMilliseconds()}");

    /// <summary>
    /// Writes the phase and the time in <paramref name="ended"/>, on a thread of the pool, so that the start does not
    /// wait for the output.
    /// </summary>
    public static void Write(string ended) => _ = Task.Run(() => Console.WriteLine($"Phase {ended}"));
}