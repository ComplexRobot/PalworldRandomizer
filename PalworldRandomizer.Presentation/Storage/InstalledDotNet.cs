namespace PalworldRandomizer.Presentation.Storage;

/// <summary>
/// The .NET that the desktop app installed for itself and on which the running process runs. It lies in a folder of its
/// own beside those of other patches. The process holds a lock on the file that marks the folder as complete until it
/// ends, so that no other process removes the folder meanwhile.
/// </summary>
public sealed class InstalledDotNet : IDisposable {
    /// <summary>
    /// The file with which the app marks a folder as a complete .NET.
    /// </summary>
    private const string _mark = "complete.txt";

    /// <summary>
    /// The folder in a .NET that holds a folder for each of its runtimes, with the version as its name.
    /// </summary>
    private static readonly string _runtimes = Path.Combine("shared", "Microsoft.NETCore.App");

    /// <summary>
    /// The folder that holds this .NET and those of other patches.
    /// </summary>
    private readonly DirectoryInfo _siblings;

    /// <summary>
    /// The version of this .NET.
    /// </summary>
    private readonly Version _version;

    /// <summary>
    /// The mark of this .NET, open for as long as the process uses it.
    /// </summary>
    private readonly FileStream _lock;

    /// <summary>
    /// Holds the .NET of <paramref name="version"/> whose open mark is <paramref name="mark"/> and which lies in
    /// <paramref name="siblings"/>.
    /// </summary>
    private InstalledDotNet(DirectoryInfo siblings, Version version, FileStream mark) {
        _siblings = siblings;
        _version = version;
        _lock = mark;
    }

    /// <summary>
    /// Holds the .NET whose runtime is in <paramref name="runtimeFolder"/>, or returns null when the app did not
    /// install it.
    /// </summary>
    public static InstalledDotNet? Hold(string runtimeFolder) {
        DirectoryInfo runtime = new(Path.TrimEndingDirectorySeparator(runtimeFolder));

        if (runtime.Parent?.Parent?.Parent is not DirectoryInfo folder || folder.Parent is not DirectoryInfo siblings
            || !Version.TryParse(runtime.Name, out Version? version)) {
            return null;
        }

        string mark = Path.Combine(folder.FullName, _mark);
        return File.Exists(mark)
            ? new(siblings, version, new(mark, FileMode.Open, FileAccess.Read, FileShare.Read))
            : null;
    }

    /// <summary>
    /// Removes each .NET of an older patch that the app installed and that no process holds.
    /// </summary>
    public void RemoveOlder() {
        foreach (DirectoryInfo folder in _siblings.GetDirectories()) {
            if (IsOlder(folder)) {
                _ = TryRemove(folder);
            }
        }
    }

    /// <inheritdoc/>
    public void Dispose() => _lock.Dispose();

    /// <summary>
    /// Whether <paramref name="folder"/> holds a runtime, and only runtimes older than this one.
    /// </summary>
    private bool IsOlder(DirectoryInfo folder) {
        DirectoryInfo runtimes = new(Path.Combine(folder.FullName, _runtimes));
        DirectoryInfo[] versions = runtimes.Exists ? runtimes.GetDirectories() : [];
        return versions.Length > 0
            && versions.All(runtime => Version.TryParse(runtime.Name, out Version? version) && version < _version);
    }

    /// <summary>
    /// Removes the .NET in <paramref name="folder"/>, its mark first, so that no start takes what is left for a
    /// complete one. Returns false when a process holds it, when it has no mark, or when the system does not let all of
    /// it go.
    /// </summary>
    private static bool TryRemove(DirectoryInfo folder) {
        string mark = Path.Combine(folder.FullName, _mark);

        try {
            new FileStream(mark, FileMode.Open, FileAccess.ReadWrite, FileShare.None, 1, FileOptions.DeleteOnClose)
                .Dispose();
            folder.Delete(true);
            return true;
        } catch (IOException) {
            return false;
        } catch (UnauthorizedAccessException) {
            return false;
        }
    }
}