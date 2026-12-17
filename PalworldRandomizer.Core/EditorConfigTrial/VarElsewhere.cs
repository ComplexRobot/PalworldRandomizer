namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Lists texts into a local typed explicitly and into one typed by <c>var</c>.
/// </summary>
public sealed class VarElsewhere {
    /// <summary>
    /// The number of parts, listed into a local typed <c>List&lt;string&gt;</c>.
    /// </summary>
    public int Explicit(IEnumerable<string> parts) {
        List<string> listed = parts.ToList();
        return listed.Count + listed.Capacity;
    }

    /// <summary>
    /// The number of parts, listed into a local typed <c>var</c>.
    /// </summary>
    public int Implicit(IEnumerable<string> parts) {
        var listed = parts.ToList();
        return listed.Count + listed.Capacity;
    }
}