namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// What the game files lack for the lists of the page beside the icons of the characters, or hold in a form that the
/// app cannot read.
/// </summary>
internal sealed class ListFaults {
    /// <summary>The most faults that <see cref="ToText"/> names, because an update can rename every row.</summary>
    private const int _mostNamed = 10;

    /// <summary>A sentence about each fault.</summary>
    private readonly List<string> _faults = [];

    /// <summary>
    /// Notes a fault with a <paramref name="sentence"/> about it.
    /// </summary>
    public void Add(string sentence) => _faults.Add(sentence);

    /// <summary>
    /// The text for the error log, or null without a fault.
    /// </summary>
    public string? ToText() {
        if (_faults.Count == 0) {
            return null;
        }

        string[] lines = ["Words, symbols or columns for the lists are missing in the game files or cannot be read.",
            .. _faults.Take(_mostNamed)];
        int unnamedCount = _faults.Count - _mostNamed;
        return string.Join('\n', unnamedCount > 0 ? [.. lines, $"Other faults: {unnamedCount}."] : lines);
    }
}