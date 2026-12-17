using System.Globalization;

using System.Text;

namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Writes a number into a builder, with an empty line between the using directives.
/// </summary>
public sealed class UsingGroupsSeparated {
    /// <summary>
    /// The value written with the invariant culture.
    /// </summary>
    public string Written(int value) =>
        new StringBuilder().Append(value.ToString(CultureInfo.InvariantCulture)).ToString();
}