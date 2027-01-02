using System.Runtime.Versioning;
using NUnit.Framework;
using PalworldRandomizer.Core.Serializer;

namespace CSharpTests;

/// <summary>
/// Tests of the store that keeps the icons as files, on a temporary folder.
/// </summary>
[FixtureLifeCycle(LifeCycle.InstancePerTestCase)]
public sealed class FileIconStoreTests : TemporaryFolder {
    /// <summary>The name of the icon that the tests write.</summary>
    private const string _name = "Icon.png";

    /// <summary>
    /// While two stores write the same icon again and again, each read gives the whole icon of one of them. So the file
    /// is whole at every moment at which a process can end. No other file stays.
    /// </summary>
    [Test]
    public async Task AnIconIsWholeWhileTwoStoresWriteIt() {
        const int length = 1_000_000;
        const int count = 300;
        byte[][] icons = [[.. Enumerable.Repeat((byte)1, length)], [.. Enumerable.Repeat((byte)2, length)]];
        new FileIconStore(PathOf("")).Write(_name, icons[0]);
        var writing = Task.WhenAll(icons.Select(icon => Task.Run(() => {
            for (int i = 0; i < count; i++) {
                new FileIconStore(PathOf("")).Write(_name, icon);
            }
        })));

        while (!writing.IsCompleted) {
            byte[] read = await File.ReadAllBytesAsync(PathOf(_name));
            Assert.That(icons.Any(icon => read.AsSpan().SequenceEqual(icon)), "A read gave a part of an icon.");
        }

        await writing;
        Assert.That(Directory.GetFiles(PathOf("")).Select(Path.GetFileName), Is.EqualTo([_name]));
    }

    /// <summary>
    /// A write fails with the reason of the system when the icon cannot get its name, and leaves no other file.
    /// </summary>
    [Test]
    public void AnIconThatCannotGetItsNameFails() {
        _ = Directory.CreateDirectory(PathOf(_name));
        Assert.That(FailureOf(_name).Message, Does.Contain(PathOf(_name)));
        Assert.That(Directory.GetFiles(PathOf("")), Is.Empty);
    }

    /// <summary>
    /// A write that fails deletes the older icon of the same name. The draft of a name as long as this one has a name
    /// that is too long for the system.
    /// </summary>
    [Test]
    public void AnIconThatCannotBeSavedLeavesNoOlderOne() {
        const int length = 250;
        string name = new('a', length);
        File.WriteAllBytes(PathOf(name), [1]);
        Assert.That(FailureOf(name).Message, Does.Not.Contain("an older one"));
        Assert.That(new FileIconStore(PathOf("")).Exists(name), Is.False);
    }

    /// <summary>
    /// A write that fails tells when the system does not delete the older icon either, as in a folder in which the user
    /// may change nothing.
    /// </summary>
    [Test]
    [SupportedOSPlatform("linux")]
    public void AnOlderIconThatStaysIsTold() {
        File.WriteAllBytes(PathOf(_name), [1]);
        UnixFileMode mode = File.GetUnixFileMode(PathOf(""));
        File.SetUnixFileMode(PathOf(""), UnixFileMode.UserRead | UnixFileMode.UserExecute);

        try {
            Assert.That(FailureOf(_name).Message, Does.Contain("an older one stays there"));
        } finally {
            File.SetUnixFileMode(PathOf(""), mode);
        }
    }

    /// <summary>
    /// Has a store write the icon named <paramref name="name"/>, which has to fail, and returns the failure.
    /// </summary>
    private IOException FailureOf(string name) =>
        Assert.Throws<IOException>(() => new FileIconStore(PathOf("")).Write(name, [2]))!;
}