namespace PalworldRandomizer.AppProcess;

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
    /// The marks of those that the app no longer needs.
    /// </summary>
    public required IReadOnlyList<string> Unneeded { get; init; }

    /// <summary>
    /// Locks the .NET on which the process runs until the caller disposes the result. Returns null when the app did not
    /// install it.
    /// </summary>
    public FileStream? Hold() =>
        Used is string mark ? new(mark, FileMode.Open, FileAccess.Read, FileShare.Read) : null;

    /// <summary>
    /// Removes each .NET that the app no longer needs and that no process holds.
    /// </summary>
    public void RemoveUnneeded() {
        foreach (string mark in Unneeded) {
            Remove(mark);
        }
    }

    /// <summary>
    /// Removes the .NET with the mark <paramref name="mark"/>, the mark first, so that no start takes what is left for
    /// a complete one. Writes the reason to the standard error when a process holds it, when it has no mark, or when
    /// the system does not let all of it go.
    /// </summary>
    private static void Remove(string mark) {
        try {
            new FileStream(mark, FileMode.Open, FileAccess.ReadWrite, FileShare.None, 1, FileOptions.DeleteOnClose)
                .Dispose();
            Directory.GetParent(mark)?.Delete(true);
        } catch (IOException failure) {
            Console.Error.WriteLine(failure.Message);
        } catch (UnauthorizedAccessException failure) {
            Console.Error.WriteLine(failure.Message);
        }
    }
}