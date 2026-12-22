using NUnit.Framework;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.Wire;

namespace ServicesTests;

/// <summary>
/// Tests of the text of the updates that presentation sends a renderer.
/// </summary>
public sealed class UpdateWriterTests {
    /// <summary>
    /// An update holds its operations in the order of the calls, each with its tag, node and values, and the next
    /// update starts empty with the next sequence.
    /// </summary>
    [Test]
    public void AnUpdateHoldsItsOperationsInOrderAndTheNextStartsEmpty() {
        UpdateWriter writer = new();
        writer.MakeText(1, ElementRole.Heading);
        writer.SetText(1, "Tab");
        writer.MakeStripEntry(2, 1);
        writer.SetAccessibleName(2, "New tab");
        writer.SetChildren(3, [(1, false), (2, true)]);
        writer.Discard([1, 2]);
        Assert.That(writer.Take(), Is.EqualTo("""{"Kind":"Update","Version":1,"Sequence":1,"Operations":["""
            + """{"Kind":"MakeText","Node":1,"Role":"Heading"},{"Kind":"SetText","Node":1,"Text":"Tab"},"""
            + """{"Kind":"MakeStripEntry","Node":2,"Content":1},"""
            + """{"Kind":"SetAccessibleName","Node":2,"Name":"New tab"},"""
            + """{"Kind":"SetChildren","Node":3,"Children":[{"Node":1,"Fills":false},{"Node":2,"Fills":true}]},"""
            + """{"Kind":"Discard","Nodes":[1,2]}]}"""));
        Assert.That(writer.Take(), Is.EqualTo("""{"Kind":"Update","Version":1,"Sequence":2,"Operations":[]}"""));
    }

    /// <summary>
    /// The places of a tab strip carry each entry's node with its numbers, and a text that looks like markup is
    /// written as an escaped string, so that it stays data.
    /// </summary>
    [Test]
    public void PlacesCarryTheirNodesAndMarkupStaysAString() {
        UpdateWriter writer = new();
        writer.SetPlaces(3, [new(4, 40, 0, 100.5, 36)], 36, 540);
        writer.SetText(5, "<b>");
        Assert.That(writer.Take(), Is.EqualTo("""{"Kind":"Update","Version":1,"Sequence":1,"Operations":["""
            + """{"Kind":"SetPlaces","Node":3,"Places":["""
            + """{"Node":4,"Left":40,"Top":0,"Width":100.5,"Height":36}],"Height":36,"TrailingLeft":540},"""
            + """{"Kind":"SetText","Node":5,"Text":"\u003Cb\u003E"}]}"""));
    }

    /// <summary>
    /// An input policy names each key press with its modifier keys, each pointer button and the modifier keys of the
    /// rule for text, and no node.
    /// </summary>
    [Test]
    public void AnInputPolicyNamesItsKeysButtonsAndModifiers() {
        UpdateWriter writer = new();
        writer.SetInputPolicy(new([
            new(ShellKey.LetterT, ShellKeyModifiers.Shift | ShellKeyModifiers.Control),
            new(ShellKey.Escape, ShellKeyModifiers.None),
        ], [PointerButton.Back], ShellKeyModifiers.Control | ShellKeyModifiers.Command, ShellKeyModifiers.Alt));
        Assert.That(writer.Take(), Is.EqualTo("""{"Kind":"Update","Version":1,"Sequence":1,"Operations":["""
            + """{"Kind":"SetInputPolicy","KeyPresses":[{"Key":"LetterT","Modifiers":["Control","Shift"]},"""
            + """{"Key":"Escape","Modifiers":[]}],"PointerButtons":["Back"]"""
            + ""","TextDroppingModifiers":["Control","Command"],"TextKeepingModifiers":["Alt"]}]}"""));
    }
}