namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// The tables and pictures for the icons of the characters that the game files lack or that the app cannot read, and
/// the rows without a path in these tables, each with the characters that would need it. The members call each of them
/// an asset.
/// </summary>
internal sealed class IconFaults {
    /// <summary>
    /// The most assets that <see cref="ToText"/> names, because an update of the game can change every picture.
    /// </summary>
    private const int _mostNamed = 10;

    /// <summary>The fault of each asset, by the path of the asset, which the name of a row follows.</summary>
    private readonly Dictionary<string, Fault> _faults = [];

    /// <summary>
    /// Whether <paramref name="asset"/> has a fault.
    /// </summary>
    public bool Has(string asset) => _faults.ContainsKey(asset);

    /// <summary>
    /// Notes that the app cannot read <paramref name="asset"/>, for the <paramref name="reason"/>.
    /// </summary>
    public void Add(string asset, string reason) => _faults.Add(asset, new(reason));

    /// <summary>
    /// Counts <paramref name="character"/> once for <paramref name="asset"/>, which has a fault.
    /// </summary>
    public void Count(string asset, string character) => _faults[asset].Characters.Add(character);

    /// <summary>
    /// The text for the error log, or null when no character needs an asset with a fault. It gives the number of
    /// characters in all and for each asset, and names those assets first that most characters need.
    /// </summary>
    public string? ToText() {
        KeyValuePair<string, Fault>[] needed = [.. _faults.Where(fault => fault.Value.Characters.Count > 0)
            .OrderByDescending(fault => fault.Value.Characters.Count)];

        if (needed.Length == 0) {
            return null;
        }

        int characterCount = needed.SelectMany(fault => fault.Value.Characters).Distinct().Count();
        string[] lines = [
            "Tables or pictures for the icons are missing in the game files or cannot be read. "
                + $"Characters concerned: {characterCount}.",
            .. needed.Take(_mostNamed).Select(fault =>
                $"Characters that need '{fault.Key}': {fault.Value.Characters.Count}. {fault.Value.Reason}"),
        ];
        int unnamedCount = needed.Length - _mostNamed;
        return string.Join('\n', unnamedCount > 0 ? [.. lines, $"Other tables and pictures: {unnamedCount}."] : lines);
    }

    /// <summary>
    /// What is wrong with an asset.
    /// </summary>
    /// <param name="Reason">A sentence about the fault, such as the message of the failed read.</param>
    private sealed record Fault(string Reason) {
        /// <summary>The internal names of the characters that need the asset.</summary>
        public HashSet<string> Characters { get; } = [];
    }
}