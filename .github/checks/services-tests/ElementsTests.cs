using NUnit.Framework;
using PalworldRandomizer.Presentation.Elements;

namespace ServicesTests;

/// <summary>
/// Tests of the elements of the window's tree on their own: the changes they announce and the actions they run.
/// </summary>
public sealed class ElementsTests {
    /// <summary>
    /// A new value is announced once, sent by the element, and setting the same value again announces nothing.
    /// </summary>
    [Test]
    public void ANewValueIsAnnouncedOnce() {
        TextElement text = new();
        List<object?> senders = Senders(text);
        text.Text = "Hello";
        text.Text = "Hello";
        Assert.That(senders, Is.EqualTo((List<object?>)[text]));
    }

    /// <summary>
    /// Hiding and disabling an element are announced once each.
    /// </summary>
    [Test]
    public void ShownAndEnabledAreAnnounced() {
        SymbolElement symbol = new();
        List<object?> senders = Senders(symbol);
        symbol.IsShown = false;
        symbol.IsEnabled = false;
        Assert.That(senders, Is.EqualTo((List<object?>)[symbol, symbol]));
    }

    /// <summary>
    /// New children are announced by their container, and a change inside a child only by that child.
    /// </summary>
    [Test]
    public void NewChildrenAreAnnouncedByTheContainer() {
        PictureElement picture = new();
        ContainerElement container = new();
        List<object?> containerSenders = Senders(container);
        List<object?> pictureSenders = Senders(picture);
        container.Children = [picture];
        picture.Name = "Flags/de.png";
        Assert.That(container.Children, Is.EqualTo((List<Element>)[picture]));
        Assert.That(containerSenders, Is.EqualTo((List<object?>)[container]));
        Assert.That(pictureSenders, Is.EqualTo((List<object?>)[picture]));
    }

    /// <summary>
    /// A container keeps its own copy of the children it is given.
    /// </summary>
    [Test]
    public void AContainerKeepsACopyOfItsChildren() {
        TextElement first = new();
        List<Element> children = [first];
        ContainerElement container = new() { Children = children };
        children.Add(new TextElement());
        Assert.That(container.Children, Is.EqualTo((List<Element>)[first]));
    }

    /// <summary>
    /// Activating a button runs its action, and asking for its context runs the action of its context.
    /// </summary>
    [Test]
    public void AButtonRunsItsActions() {
        List<string> runs = [];
        ButtonElement button = new(() => runs.Add("activate"), () => runs.Add("context")) {
            Content = new TextElement()
        };
        button.Activate();
        button.RequestContext();
        Assert.That(runs, Is.EqualTo((List<string>)["activate", "context"]));
    }

    /// <summary>
    /// Asking for the context of a button without one runs nothing.
    /// </summary>
    [Test]
    public void AButtonWithoutContextRunsNothingForIt() {
        int activations = 0;
        ButtonElement button = new(() => activations++) { Content = new TextElement() };
        button.RequestContext();
        Assert.That(activations, Is.Zero);
    }

    /// <summary>
    /// An edit puts its text into the box, announces it once and runs the box's action with it.
    /// </summary>
    [Test]
    public void AnEditTakesTheTextAndRunsTheAction() {
        List<string> edits = [];
        TextBoxElement box = new(edits.Add);
        List<object?> senders = Senders(box);
        box.Edit("pal");
        Assert.That(box.Text, Is.EqualTo("pal"));
        Assert.That(edits, Is.EqualTo((List<string>)["pal"]));
        Assert.That(senders, Is.EqualTo((List<object?>)[box]));
    }

    /// <summary>
    /// A pop-up list starts closed, and a pick closes it and runs its action with the index of the item.
    /// </summary>
    [Test]
    public void APickClosesTheListAndRunsTheAction() {
        List<int> picks = [];
        PopUpListElement list = new(picks.Add) { Items = [new TextElement(), new TextElement()] };
        Assert.That(list.IsShown, Is.False);
        list.IsShown = true;
        list.Pick(1);
        Assert.That(list.IsShown, Is.False);
        Assert.That(picks, Is.EqualTo((List<int>)[1]));
    }

    /// <summary>
    /// The senders of the changes that <paramref name="element"/> announces from now on, in their order.
    /// </summary>
    private static List<object?> Senders(Element element) {
        List<object?> senders = [];
        element.Changed += (sender, _) => senders.Add(sender);
        return senders;
    }
}