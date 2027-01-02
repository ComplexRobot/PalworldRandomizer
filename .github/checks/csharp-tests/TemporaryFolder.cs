namespace CSharpTests;

/// <summary>
/// An object with a temporary folder of its own, which goes with the object.
/// </summary>
public abstract class TemporaryFolder : IDisposable {
    /// <summary>The folder.</summary>
    private readonly string _folder = Directory.CreateTempSubdirectory().FullName;

    /// <summary>
    /// The path of the file or folder with that name in the folder, or that of the folder itself for an empty name.
    /// </summary>
    public string PathOf(string name) => Path.Combine(_folder, name);

    /// <summary>
    /// Deletes the folder with everything in it.
    /// </summary>
    public void Dispose() => Directory.Delete(_folder, true);
}