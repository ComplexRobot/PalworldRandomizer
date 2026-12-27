using NUnit.Framework;
using PalworldRandomizer.Core.Serializer;

namespace CSharpTests;

/// <summary>
/// Tests of the store that keeps the icons as files, on a temporary folder.
/// </summary>
public sealed class FileIconStoreTests {
    /// <summary>The name of the icon that the tests write.</summary>
    private const string _name = "Icon.png";

    /// <summary>The folder of the running test.</summary>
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
    /// While two stores write the same icon again and again, each read gives the whole icon of one of them. So the file
    /// is whole at every moment at which a process can end. No other file stays.
    /// </summary>
    [Test]
    public async Task AnIconIsWholeWhileTwoStoresWriteIt() {
        const int length = 1_000_000;
        const int count = 300;
        byte[][] icons = [[.. Enumerable.Repeat((byte)1, length)], [.. Enumerable.Repeat((byte)2, length)]];
        FileIconStore store = new(_folder);
        store.Write(_name, icons[0]);
        var writing = Task.WhenAll(icons.Select(icon => Task.Run(() => {
            for (int i = 0; i < count; i++) {
                new FileIconStore(_folder).Write(_name, icon);
            }
        })));

        while (!writing.IsCompleted) {
            byte[] read = await store.ReadAsync(_name);
            Assert.That(icons.Any(icon => read.AsSpan().SequenceEqual(icon)), "A read gave a part of an icon.");
        }

        await writing;
        Assert.That(Directory.GetFiles(_folder).Select(Path.GetFileName), Is.EqualTo([_name]));
    }

    /// <summary>
    /// A write fails with the reason of the system when the icon cannot get its name, and leaves no other file.
    /// </summary>
    [Test]
    public void AnIconThatCannotGetItsNameFails() {
        _ = Directory.CreateDirectory(Path.Combine(_folder, _name));
        Assert.That(() => new FileIconStore(_folder).Write(_name, [1]), Throws.InstanceOf<SystemException>());
        Assert.That(Directory.GetFiles(_folder), Is.Empty);
    }
}