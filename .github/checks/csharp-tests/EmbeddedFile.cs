namespace CSharpTests;

/// <summary>
/// The files that the C# tests embed.
/// </summary>
internal static class EmbeddedFile {
    /// <summary>
    /// Opens the file that the C# tests embed under the name given.
    /// </summary>
    /// <param name="name">The name of the embedded file.</param>
    /// <returns>The stream of the file.</returns>
    /// <exception cref="FileNotFoundException">The C# tests embed no file of that name.</exception>
    public static Stream Open(string name) => typeof(EmbeddedFile).Assembly.GetManifestResourceStream(name)
        ?? throw new FileNotFoundException($"The C# tests embed no file {name}.");
}