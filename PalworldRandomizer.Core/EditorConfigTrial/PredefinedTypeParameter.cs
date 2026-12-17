namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Takes one parameter typed by its framework name and one typed by its keyword.
/// </summary>
public sealed class PredefinedTypeParameter {
    /// <summary>
    /// The value plus one, with the parameter typed <c>Int32</c>.
    /// </summary>
    public int Framework(Int32 value) => value + 1;

    /// <summary>
    /// The value plus one, with the parameter typed <c>int</c>.
    /// </summary>
    public int Keyword(int value) => value + 1;
}