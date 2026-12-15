namespace ProbeTree;

// Stand-in for presentation: a tree of abstract elements that a UI only renders.
public sealed record Node(
    string Kind,
    string? Text = null,
    string? Symbol = null,
    double X = 0,
    double Y = 0,
    IReadOnlyList<Node>? Children = null);

public static class Sample
{
    public const string Title = "Palworld Randomizer";

    // Code points from Microsoft's FluentSystemIcons-Regular.json.
    public const string Settings = "\uf6a9";
    public const string Add = "\uf109";

    public static Node TitleArea { get; } = new("canvas", Children:
    [
        new("tab", "Randomizer", X: 8, Y: 4),
        new("tab", "Generate", X: 136, Y: 4),
        new("button", Symbol: Add, X: 248, Y: 4),
    ]);

    public static Node Page { get; } = new("column", Children:
    [
        new("text", "Text from the tree"),
        new("button", "Settings", Settings),
        new("textbox", "Type here"),
    ]);
}
