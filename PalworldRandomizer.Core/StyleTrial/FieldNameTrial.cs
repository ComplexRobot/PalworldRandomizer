namespace PalworldRandomizer.Core.StyleTrial;

/// <summary>
/// Joins a prefix and a suffix that two private fields hold, one named without and one with the leading underscore.
/// </summary>
public sealed class FieldNameTrial(string prefix, string suffix) {
    /// <summary>
    /// The prefix, in a field named without the leading underscore.
    /// </summary>
    private readonly string start = prefix;

    /// <summary>
    /// The suffix, in a field named with the leading underscore.
    /// </summary>
    private readonly string _end = suffix;

    /// <summary>
    /// The prefix followed by the suffix.
    /// </summary>
    public string Joined => start + _end;
}