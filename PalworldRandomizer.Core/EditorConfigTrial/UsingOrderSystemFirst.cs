using Newtonsoft.Json;
using System.Text;

namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Serializes a value and joins texts, with a using directive of another namespace above the System one.
/// </summary>
public sealed class UsingOrderSystemFirst {
    /// <summary>
    /// The value as JSON.
    /// </summary>
    public string Serialized(object value) => JsonConvert.SerializeObject(value);

    /// <summary>
    /// The parts joined by commas.
    /// </summary>
    public string Joined(IEnumerable<string> parts) => new StringBuilder().AppendJoin(',', parts).ToString();
}