using NUnit.Framework;

namespace CSharpTests;

/// <summary>
/// Tests on the made-up game files, which all tests of a class share.
/// </summary>
public abstract class MadeUpGameFileTests {
    /// <summary>The made-up game files.</summary>
    private protected MadeUpGameFiles Files { get; } = new();

    /// <summary>
    /// Deletes the made-up game files.
    /// </summary>
    [OneTimeTearDown]
    public void DeleteFiles() => Files.Dispose();
}