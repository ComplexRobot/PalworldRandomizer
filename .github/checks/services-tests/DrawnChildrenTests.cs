using NUnit.Framework;
using PalworldRandomizer.Presentation.Elements;

namespace ServicesTests;

/// <summary>
/// Tests of what a UI drew for the children of a container: which children are drawn and which keep their drawing.
/// </summary>
public sealed class DrawnChildrenTests {
    /// <summary>
    /// A child that stays keeps its drawing, and only a new child is drawn.
    /// </summary>
    [Test]
    public void OnlyANewChildIsDrawn() {
        TextElement first = new();
        TextElement second = new();
        TextElement third = new();
        List<Element> drawnElements = [];
        DrawnChildren<object> children = new(child => {
            drawnElements.Add(child);
            return new();
        });
        IReadOnlyList<object> before = children.Of([first, second]);
        IReadOnlyList<object> after = children.Of([second, third]);
        Assert.That(after[0], Is.SameAs(before[1]));
        Assert.That(drawnElements, Is.EqualTo((List<Element>)[first, second, third]));
    }

    /// <summary>
    /// A child that has left and comes back is drawn again.
    /// </summary>
    [Test]
    public void AChildThatCameBackIsDrawnAgain() {
        TextElement child = new();
        DrawnChildren<object> children = new(static _ => new());
        IReadOnlyList<object> first = children.Of([child]);
        children.Of([]);
        IReadOnlyList<object> again = children.Of([child]);
        Assert.That(again[0], Is.Not.SameAs(first[0]));
    }
}