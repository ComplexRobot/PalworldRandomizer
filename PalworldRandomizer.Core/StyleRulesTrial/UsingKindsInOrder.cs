using System.Text;
using Newtonsoft.Json;
using static System.Math;
using Invariant = System.Globalization.CultureInfo;

namespace PalworldRandomizer.Core.StyleRulesTrial;

/// <summary>
/// Uses a namespace of System, one of another namespace, a static using of System after it and an alias of a System
/// type after them, as organizing usings orders the kinds.
/// </summary>
public sealed class UsingKindsInOrder {
    /// <summary>
    /// The larger value as JSON, written into a builder with the invariant culture.
    /// </summary>
    public string Larger(int first, int second) => new StringBuilder()
        .Append(JsonConvert.SerializeObject(Max(first, second).ToString(Invariant.InvariantCulture)))
        .ToString();
}