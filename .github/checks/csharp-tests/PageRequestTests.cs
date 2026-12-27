using NUnit.Framework;
using PalworldRandomizer.Desktop;

namespace CSharpTests;

/// <summary>
/// Tests of how the app's process reads a request of the page.
/// </summary>
public sealed class PageRequestTests {
    /// <summary>
    /// Both kinds of requests are read with all their parts, whatever the order.
    /// </summary>
    [Test]
    public void ARequestIsReadInAnyOrder() {
        Assert.That(PageRequest.Read(AppProcess.LoadLine(1, "a.pak", "m.usmap")),
            Is.EqualTo(new PageRequest.Load(1, "", "a.pak", "m.usmap")));
        Assert.That(PageRequest.Read("""{"Request":2,"Kind":"Stop"}"""), Is.EqualTo(new PageRequest.Stop(2)));
    }

    /// <summary>
    /// A line that holds no whole request is refused with an error that shows the line.
    /// </summary>
    [TestCase("")]
    [TestCase("text")]
    [TestCase("null")]
    [TestCase("{}")]
    [TestCase("""{"Request":1}""")]
    [TestCase("""{"Kind":"Other","Request":1}""")]
    [TestCase("""{"Kind":"Stop"}""")]
    [TestCase("""{"Kind":"Stop","Request":"1"}""")]
    [TestCase("""{"Kind":"Stop","Request":1,"Archive":"a.pak"}""")]
    [TestCase("""{"Kind":"Load","Request":1,"SavedGameVersion":"","Archive":"a.pak"}""")]
    [TestCase("""{"Kind":"Load","Request":1,"SavedGameVersion":"","Archive":"a.pak","Mappings":null}""")]
    public void ALineWithoutAWholeRequestIsRefused(string line) => Assert.That(() => PageRequest.Read(line),
        Throws.TypeOf<InvalidDataException>().With.Message.EndsWith($" is no request: {line}"));
}