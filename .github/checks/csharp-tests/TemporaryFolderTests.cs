using NUnit.Framework;

namespace CSharpTests;

/// <summary>
/// Tests that each get a temporary folder of their own.
/// </summary>
public abstract class TemporaryFolderTests {
    /// <summary>The folder of the running test.</summary>
    protected string Folder { get; private set; } = "";

    /// <summary>
    /// Creates the folder of the test.
    /// </summary>
    [SetUp]
    public void CreateFolder() => Folder = Directory.CreateTempSubdirectory().FullName;

    /// <summary>
    /// Deletes the folder of the test.
    /// </summary>
    [TearDown]
    public void DeleteFolder() => Directory.Delete(Folder, true);
}