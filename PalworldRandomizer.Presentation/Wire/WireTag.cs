namespace PalworldRandomizer.Presentation.Wire;

/// <summary>
/// The tags in the field <see cref="WireField.Kind"/> of a whole message, one for each kind of message.
/// </summary>
internal static class WireTag {
    /// <summary>
    /// The tag of an update, which presentation sends a renderer.
    /// </summary>
    public const string Update = "Update";

    /// <summary>
    /// The tag of a report, which a renderer sends presentation.
    /// </summary>
    public const string Report = "Report";

    /// <summary>
    /// The tag of a query, which a renderer sends presentation in a call that returns the decision.
    /// </summary>
    public const string Query = "Query";

    /// <summary>
    /// The tag of a decision, which presentation returns for a query.
    /// </summary>
    public const string Decision = "Decision";
}