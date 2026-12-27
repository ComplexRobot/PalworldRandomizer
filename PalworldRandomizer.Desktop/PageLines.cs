using System.Text;

namespace PalworldRandomizer.Desktop;

/// <summary>
/// The lines that the page sends to the app's process.
/// </summary>
public static class PageLines {
    /// <summary>
    /// Yields each line of <paramref name="fromPage"/> once its end has arrived, until the stream ends. Drops a last
    /// line without an end, because the host was killed while it wrote that line.
    /// </summary>
    public static IEnumerable<string> Read(Stream fromPage) {
        using StreamReader reader = new(fromPage);
        StringBuilder line = new();
        int next;

        while ((next = reader.Read()) >= 0) {
            if (next == '\n') {
                yield return line.ToString();
                _ = line.Clear();
            } else {
                _ = line.Append((char)next);
            }
        }
    }
}