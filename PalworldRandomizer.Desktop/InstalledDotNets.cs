namespace PalworldRandomizer.Desktop;

/// <summary>
/// What the page of the desktop app tells the app's process about each .NET that the app installed for itself. Each
/// lies in a folder of its own with a file that marks it as complete, and the path of that file stands for it here. A
/// process holds a lock on the mark of its .NET until it ends, so that no other process removes the folder meanwhile.
/// </summary>
public sealed class InstalledDotNets {
    /// <summary>
    /// The mark of the .NET on which the process runs, or null when the app did not install that one.
    /// </summary>
    public required string? Used { get; init; }

    /// <summary>
    /// The marks of those that the app no longer needs. The program of another version of the app, which has a folder
    /// of its own too, stands among them and is its own mark.
    /// </summary>
    public required IReadOnlyList<string> Unneeded { get; init; }

    /// <summary>
    /// Locks the .NET on which the process runs until the caller disposes the result. Returns null when the app did not
    /// install it.
    /// </summary>
    public FileStream? Hold() =>
        Used is string mark ? new(mark, FileMode.Open, FileAccess.Read, FileShare.Read) : null;

    /// <summary>
    /// Removes each .NET that the app no longer needs and each program of another version of the app, and writes a line
    /// to <paramref name="reasons"/> for each that stays. Leaves out a folder without its mark, which another process
    /// removed or may still be filling.
    /// </summary>
    public void RemoveUnneeded(TextWriter reasons) {
        foreach (string mark in Unneeded.Where(File.Exists)) {
            Remove(mark, reasons);
        }
    }

    /// <summary>
    /// Removes the .NET or the program with the mark <paramref name="mark"/>, the mark first, so that no start takes
    /// what is left for a complete one. Writes why to <paramref name="reasons"/> when a process holds it or when the
    /// system does not let all of it go.
    /// </summary>
    private static void Remove(string mark, TextWriter reasons) {
        try {
            new FileStream(mark, FileMode.Open, FileAccess.ReadWrite, FileShare.None, 1, FileOptions.DeleteOnClose)
                .Dispose();
            Directory.GetParent(mark)?.Delete(true);
        } catch (IOException failure) {
            reasons.WriteLine(failure.Message);
        } catch (UnauthorizedAccessException failure) {
            reasons.WriteLine(failure.Message);
        }
    }
}