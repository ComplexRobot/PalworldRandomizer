using System.Text.Json;
using NUnit.Framework;
using PalworldRandomizer.AppProcess;

namespace CSharpTests;

/// <summary>
/// Tests of what the app's process does with each .NET that the desktop app installed for itself, on folders in a
/// temporary folder.
/// </summary>
public sealed class InstalledDotNetsTests {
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
    /// Only the .NET that the app no longer needs goes, with everything in its folder.
    /// </summary>
    [Test]
    public void OnlyAnUnneededDotNetGoes() {
        InstalledDotNets installed = new() { Used = Install("own"), Unneeded = [Install("older"), Install("damaged")] };
        _ = Install("newer");

        using (installed.Hold()) {
            installed.RemoveUnneeded();
        }

        Assert.That(FolderNames(), Is.EqualTo(["newer", "own"]));
    }

    /// <summary>
    /// An unneeded .NET stays whole while a process holds it, and goes once none does.
    /// </summary>
    [Test]
    public void AnUnneededDotNetInUseStaysUntilItIsFree() {
        string mark = Install("older");
        InstalledDotNets installed = new() { Used = null, Unneeded = [mark] };

        using (new InstalledDotNets { Used = mark, Unneeded = [] }.Hold()) {
            installed.RemoveUnneeded();
            Assert.That(File.Exists(mark));
            Assert.That(File.Exists(Path.Combine(_folder, "older", "library.dll")));
        }

        installed.RemoveUnneeded();
        Assert.That(FolderNames(), Is.Empty);
    }

    /// <summary>
    /// The standard error names the mark of a .NET that cannot go.
    /// </summary>
    [Test]
    public void TheStandardErrorNamesADotNetThatStays() {
        string mark = Install("older");
        InstalledDotNets installed = new() { Used = mark, Unneeded = [mark] };
        TextWriter standardError = Console.Error;
        using StringWriter written = new();
        Console.SetError(written);

        try {
            using (installed.Hold()) {
                installed.RemoveUnneeded();
            }
        } finally {
            Console.SetError(standardError);
        }

        Assert.That(written.ToString(), Does.Contain(mark));
    }

    /// <summary>
    /// A folder that lost its mark is not touched, since an app may still be filling it, and the others go.
    /// </summary>
    [Test]
    public void AFolderWithoutItsMarkStays() {
        InstalledDotNets installed = new() { Used = null, Unneeded = [Install("filling"), Install("older")] };
        File.Delete(installed.Unneeded[0]);
        installed.RemoveUnneeded();
        Assert.That(FolderNames(), Is.EqualTo(["filling"]));
    }

    /// <summary>
    /// A .NET that the app did not install is not held.
    /// </summary>
    [Test]
    public void ADotNetOfTheSystemIsNotHeld() {
        using FileStream? held = new InstalledDotNets { Used = null, Unneeded = [] }.Hold();
        Assert.That(held, Is.Null);
    }

    /// <summary>
    /// The text of the page gives both parts, and one that lacks a part is refused.
    /// </summary>
    [Test]
    public void ATextWithoutAPartIsRefused() {
        var installed = JsonSerializer.Deserialize<InstalledDotNets>("""{"Used":null,"Unneeded":["mark"]}""");
        Assert.That(installed?.Unneeded, Is.EqualTo(["mark"]));
        Assert.That(() => JsonSerializer.Deserialize<InstalledDotNets>("""{"Unneeded":[]}"""),
            Throws.InstanceOf<JsonException>());
    }

    /// <summary>
    /// Puts a complete .NET into the folder <paramref name="name"/> and returns the path of its mark.
    /// </summary>
    private string Install(string name) {
        string folder = Directory.CreateDirectory(Path.Combine(_folder, name)).FullName;
        string mark = Path.Combine(folder, "mark");
        File.WriteAllText(Path.Combine(folder, "library.dll"), "");
        File.WriteAllText(mark, "");
        return mark;
    }

    /// <summary>
    /// The names of the folders that are left, in alphabetical order.
    /// </summary>
    private IEnumerable<string> FolderNames() => new DirectoryInfo(_folder).GetDirectories()
        .Select(folder => folder.Name)
        .Order(StringComparer.Ordinal);
}