using System.Text.Json;
using NUnit.Framework;
using PalworldRandomizer.Desktop;

namespace CSharpTests;

/// <summary>
/// The test of which packages of the app bring native libraries. Such a package fails on each system for which it
/// brings none, and that shows only when the app calls it there. The desktop app and the browser app get their packages
/// from the same project.
/// </summary>
public sealed class NativeLibraryTests {
    /// <summary>
    /// Blake3 alone brings a native library, and none for the browser. CUE4Parse needs the package, but the app loads
    /// the game data without a call of it.
    /// </summary>
    [Test]
    public void OnlyBlake3BringsANativeLibrary() {
        string list = Path.ChangeExtension(typeof(InstalledDotNets).Assembly.Location, ".deps.json");
        using var dependencies = JsonDocument.Parse(File.ReadAllText(list));
        IEnumerable<string> packages = dependencies.RootElement.GetProperty("targets").EnumerateObject()
            .SelectMany(target => target.Value.EnumerateObject())
            .Where(package => BringsNativeLibrary(package.Value))
            .Select(package => package.Name.Split('/')[0]);
        Assert.That(packages, Is.EqualTo(["Blake3"]),
            "Another package brings a native library, without which the app fails where that library is missing.");
    }

    /// <summary>
    /// Whether one of the package's files for a single system is a native library.
    /// </summary>
    private static bool BringsNativeLibrary(JsonElement package) =>
        package.TryGetProperty("runtimeTargets", out JsonElement files)
            && files.EnumerateObject().Any(file => file.Value.GetProperty("assetType").ValueEquals("native"));
}