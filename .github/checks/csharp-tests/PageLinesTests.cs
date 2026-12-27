using NUnit.Framework;
using PalworldRandomizer.Desktop;

namespace CSharpTests;

/// <summary>
/// The test of how the app's process splits what the page sends into lines.
/// </summary>
public sealed class PageLinesTests {
    /// <summary>
    /// Every line with an end counts, also an empty one, and the start of a line that never ended does not.
    /// </summary>
    [Test]
    public void ALineCountsOnceItHasEnded() {
        using MemoryStream sent = new("first \u00e9\n\nthird\nfour"u8.ToArray());
        Assert.That(PageLines.Read(sent), Is.EqualTo(["first \u00e9", "", "third"]));
    }
}