using NUnit.Framework;
using PalworldRandomizer.Presentation.Storage;

namespace ServicesTests;

/// <summary>
/// Tests of the .NET that the desktop app installed for itself, on folders in a temporary folder.
/// </summary>
public sealed class InstalledDotNetTests {
    /// <summary>
    /// The folder of the running test, which holds one folder for each .NET.
    /// </summary>
    private string _folder = "";

    /// <summary>
    /// Creates the folder of the test.
    /// </summary>
    [SetUp]
    public void CreateFolder() => _folder = Directory.CreateTempSubdirectory().FullName;

    /// <summary>
    /// Deletes the folder of the test.
    /// </summary>
    [TearDown]
    public void DeleteFolder() => Directory.Delete(_folder, true);

    /// <summary>
    /// Only the .NET of older patches go, and their versions count as numbers.
    /// </summary>
    [Test]
    public void OlderPatchesGoAndOthersStay() {
        string runtime = Install("own", "11.0.10");
        _ = Install("older", "11.0.9");
        _ = Install("same", "11.0.10");
        _ = Install("newer", "11.0.11");
        using InstalledDotNet? dotNet = InstalledDotNet.Hold(runtime);
        dotNet?.RemoveOlder();
        Assert.That(FolderNames(), Is.EqualTo(["newer", "own", "same"]));
    }

    /// <summary>
    /// An older .NET stays whole while a process holds it, and goes once none does.
    /// </summary>
    [Test]
    public void AnOlderPatchInUseStaysUntilItIsFree() {
        string runtime = Install("own", "11.0.2");
        string older = Install("older", "11.0.1");
        using InstalledDotNet? dotNet = InstalledDotNet.Hold(runtime);

        using (InstalledDotNet.Hold(older)) {
            dotNet?.RemoveOlder();
            Assert.That(File.Exists(Path.Combine(_folder, "older", "complete.txt")));
            Assert.That(File.Exists(Path.Combine(older, "library.dll")));
        }

        dotNet?.RemoveOlder();
        Assert.That(FolderNames(), Is.EqualTo(["own"]));
    }

    /// <summary>
    /// A folder without the mark of the app is not touched, since an app may still be filling it.
    /// </summary>
    [Test]
    public void AnIncompleteFolderStays() {
        string runtime = Install("own", "11.0.2");
        string filling = Install("filling", "11.0.1");
        File.Delete(Path.Combine(_folder, "filling", "complete.txt"));
        using InstalledDotNet? dotNet = InstalledDotNet.Hold(runtime);
        dotNet?.RemoveOlder();
        Assert.That(File.Exists(Path.Combine(filling, "library.dll")));
    }

    /// <summary>
    /// A .NET that the user or the system installed is none of the app.
    /// </summary>
    [Test]
    public void ADotNetWithoutTheMarkIsNotHeld() {
        string runtime = Install("dotnet", "11.0.2");
        File.Delete(Path.Combine(_folder, "dotnet", "complete.txt"));
        using InstalledDotNet? dotNet = InstalledDotNet.Hold(runtime);
        Assert.That(dotNet, Is.Null);
    }

    /// <summary>
    /// Puts a complete .NET of <paramref name="version"/> into the folder <paramref name="name"/> and returns the
    /// folder of its runtime, with a separator at its end, as .NET gives it.
    /// </summary>
    private string Install(string name, string version) {
        string runtime = Path.Combine(_folder, name, "shared", "Microsoft.NETCore.App", version);
        _ = Directory.CreateDirectory(runtime);
        File.WriteAllText(Path.Combine(runtime, "library.dll"), "");
        File.WriteAllText(Path.Combine(_folder, name, "complete.txt"), "");
        return runtime + Path.DirectorySeparatorChar;
    }

    /// <summary>
    /// The names of the folders that are left, in alphabetical order.
    /// </summary>
    private IEnumerable<string> FolderNames() => new DirectoryInfo(_folder).GetDirectories()
        .Select(folder => folder.Name)
        .Order(StringComparer.Ordinal);
}