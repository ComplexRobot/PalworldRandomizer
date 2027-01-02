using NUnit.Framework;

namespace CSharpTests;

/// <summary>
/// The made-up game files that all tests share. Python writes them once, when the first test needs them, and they go
/// after the last test.
/// </summary>
[SetUpFixture]
internal sealed class SharedGameFiles {
    /// <summary>The files, once a test needed them.</summary>
    private static readonly Lazy<MadeUpGameFiles> _files = new(() => new());

    /// <summary>The files. No test changes them.</summary>
    public static MadeUpGameFiles Files => _files.Value;

    /// <summary>
    /// Deletes the files.
    /// </summary>
    [OneTimeTearDown]
    public void DeleteFiles() {
        if (_files.IsValueCreated) {
            Files.Dispose();
        }
    }
}