using static Newtonsoft.Json.JsonConvert;
using static System.Math;

namespace PalworldRandomizer.Core.StyleRulesTrial;

/// <summary>
/// Serializes the larger of two values, with a static using of another namespace above the System one.
/// </summary>
public sealed class UsingStaticOrder {
    /// <summary>
    /// The larger value as JSON.
    /// </summary>
    public string Larger(int first, int second) => SerializeObject(Max(first, second));
}